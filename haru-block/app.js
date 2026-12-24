/* ⏰ 잔소리 스케줄러 — 앱 로직 (구 하루 블록, 주소·저장 키 haru-block/hb:* 유지)
   회원가입·로그인 없음 · 개인정보 수집 0 · 외부 서버 저장 0
   저장: localStorage(일정·설정·기록) + IndexedDB(부모 목소리 녹음, 기기 안에만)
   가족 연결: 6자리 코드 · WebRTC P2P(PeerJS 신호 교환만, 내용은 기기 사이 직접) */
(function () {
  'use strict';

  var D = window.HB_DATA;
  var VP = window.HB_VOICE_PACKS || null;  // v11: 52종 말투 팩 (voice-packs.js)
  var TAGS = D.TAGS, TAG_MAP = D.TAG_MAP, MODES = D.MODES, MODE_MAP = D.MODE_MAP,
      PRESETS = D.PRESETS, MODE_DEFAULT = D.MODE_DEFAULT, TONES = D.TONES, TONE_MAP = D.TONE_MAP,
      STAGES = D.STAGES, CATS = D.CATS, CAT_MAP = D.CAT_MAP, PHRASES = D.PHRASES,
      STICKERS = D.STICKERS, STAR_LABELS = D.STAR_LABELS, STAR_SUBS = D.STAR_SUBS,
      LINK_LIST = D.LINK_LIST, FINISH_LINES = D.FINISH_LINES;

  /* ───────────────────────── 기본 도우미 ───────────────────────── */
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function uid(p) { return (p || 'b') + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36); }
  function dateKey(d) { d = d || new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function nowMins(d) { d = d || new Date(); return d.getHours() * 60 + d.getMinutes(); }
  function nowSecs(d) { d = d || new Date(); return d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds(); }
  function fmtHM(m) { var t = ((Math.round(m) % 1440) + 1440) % 1440; return pad(Math.floor(t / 60)) + ':' + pad(t % 60); }
  function fmtEnd(m) { return (m >= 1440 && m % 1440 === 0) ? '24:00' : fmtHM(m); }
  function parseHM(s) {
    var m = /^(\d{1,2}):(\d{2})/.exec(String(s || ''));
    if (!m) return null;
    var h = +m[1], mi = +m[2];
    if (h > 23 || mi > 59) return null;
    return h * 60 + mi;
  }
  function fmtDur(min) {
    min = Math.max(0, Math.round(min));
    var h = Math.floor(min / 60), m = min % 60;
    if (h && m) return h + '시간 ' + m + '분';
    if (h) return h + '시간';
    return m + '분';
  }
  function fmtLeft(sec) {
    sec = Math.max(0, Math.ceil(sec));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    if (h) return h + ':' + pad(m) + ':' + pad(s);
    return pad(m) + ':' + pad(s);
  }
  function fmtLeftKo(sec) {
    sec = Math.max(0, Math.ceil(sec));
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    if (h) return h + '시간 ' + m + '분';
    if (m) return m + '분 ' + s + '초';
    return s + '초';
  }
  var WK = ['일요일', '월요일', '화요일', '수요일', '목요일', '금요일', '토요일'];
  function dateKo(d, short) {
    d = d || new Date();
    var md = (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ';
    if (short) return md + '(' + WK[d.getDay()].charAt(0) + ')';
    return md + WK[d.getDay()];
  }
  function clockKo(d) {
    var h = d.getHours(); var ap = h < 12 ? '오전' : '오후';
    var hh = h % 12; if (hh === 0) hh = 12;
    return ap + ' ' + hh + ':' + pad(d.getMinutes());
  }
  function tagOf(name) { return TAG_MAP[name] || TAG_MAP['생활']; }
  function blockEnd(b) { return b.start + b.dur; }
  function isStudy(b) { return !!tagOf(b.tag).study; }
  function starsTxt(n) { n = n || 0; var s = ''; for (var i = 1; i <= 3; i++) s += i <= n ? '★' : '☆'; return s; }

  var ICO = {
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 12.6l5 5L19.5 6.6"/></svg>',
    cal: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="15.5" rx="4"/><path d="M8 3.5v3M16 3.5v3M3.5 10h17"/></svg>',
    timer: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4l2.6 1.7M9.5 3h5"/></svg>',
    nag: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6.5A3.5 3.5 0 0 1 7.5 3h9A3.5 3.5 0 0 1 20 6.5v6A3.5 3.5 0 0 1 16.5 16H11l-4.5 3.8V16H7.5A3.5 3.5 0 0 1 4 12.5z"/><path d="M8.5 8.5h7M8.5 11.8h4.5"/></svg>',
    fam: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="8.5" cy="7.8" r="3"/><circle cx="16.2" cy="9.3" r="2.3"/><path d="M3.4 19c.4-3.2 2.4-5 5.1-5s4.7 1.8 5.1 5M13.6 13.7c.6-1 1.6-1.6 2.8-1.6 2.1 0 3.6 1.5 4 4.1"/></svg>',
    stand: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2.8" y="4" width="18.4" height="12.5" rx="2.6"/><path d="M8.5 20h7M12 16.5V20"/></svg>',
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l4.2-1 10-10a2.4 2.4 0 0 0-3.4-3.4l-10 10z"/><path d="M13.5 6.8l3.4 3.4"/></svg>'
  };

  /* ═════════════ v13.4: 직접 그린 커스텀 SVG 아이콘 세트 ═════════════
     24×24 · 둥근 선 끝(round) · 1.9px 스트로크 · currentColor(낮 #26221D / 밤 #F3EEE6) + 포인트(si-pt: 낮 #EB6534 / 밤 #FF8A58)
     OS 이모지(⏸ ▶ ↺ ✓ 📅 🖥️ 🔔 등)는 기기·폰트마다 깨지거나 뭉개져서 핵심 제어 버튼은 전부 이 세트로 그린다. */
  var SVGS = {
    bell: '<path d="M12 3.3c-3.3 0-5.3 2.45-5.3 5.65v3.35l-1.8 2.95c-.3.5.07 1.15.65 1.15h12.9c.58 0 .95-.65.65-1.15l-1.8-2.95V8.95c0-3.2-2-5.65-5.3-5.65z"/><path class="si-pt" d="M9.75 19.35a2.45 2.45 0 0 0 4.5 0"/>',
    bellOff: '<path d="M12 3.3c-3.3 0-5.3 2.45-5.3 5.65v3.35l-1.8 2.95c-.3.5.07 1.15.65 1.15h12.9c.58 0 .95-.65.65-1.15l-1.8-2.95V8.95c0-3.2-2-5.65-5.3-5.65z"/><path d="M9.75 19.35a2.45 2.45 0 0 0 4.5 0"/><path d="M4.2 3.9l15.6 16.2"/>',
    bellCheck: '<path d="M12 3.3c-3.3 0-5.3 2.45-5.3 5.65v3.35l-1.8 2.95c-.3.5.07 1.15.65 1.15h12.9c.58 0 .95-.65.65-1.15l-1.8-2.95V8.95c0-3.2-2-5.65-5.3-5.65z"/><path class="si-pt" d="M8.8 13.6l2.1 2.1 4.1-4.3"/>',
    pauseBars: '<rect x="6.1" y="4.6" width="4.4" height="14.8" rx="1.5" fill="currentColor" stroke="none"/><rect x="13.5" y="4.6" width="4.4" height="14.8" rx="1.5" fill="currentColor" stroke="none"/>',
    play: '<path d="M7.3 4.95c0-.86.94-1.4 1.68-.96l11.1 7.05c.7.45.7 1.47 0 1.92l-11.1 7.05c-.74.44-1.68-.1-1.68-.96V4.95z" fill="currentColor" stroke="none"/>',
    reset: '<path d="M4.9 9.4A7.7 7.7 0 1 1 4.5 14.2"/><path d="M4.7 4.5v5h5"/>',
    check: '<path d="M4.7 12.5l4.7 4.7L19.4 6.9"/>',
    clock: '<circle cx="12" cy="12" r="8.2"/><path d="M12 7.6v4.6l3 1.9"/>',
    sliders: '<path d="M4.5 8h10.2M18.6 8h.9M4.5 16h1.4M10.2 16h9.3"/><circle cx="16.65" cy="8" r="2.2"/><circle cx="8.05" cy="16" r="2.2"/>',
    plus: '<path d="M12 5.2v13.6M5.2 12h13.6"/>',
    calendar: '<rect x="3.4" y="4.7" width="17.2" height="15.9" rx="3.2"/><path d="M8 2.9v3.5M16 2.9v3.5"/><path class="si-pt" d="M3.6 9.6h16.8"/>',
    shield: '<path d="M12 3.1l7 2.6v5.5c0 4.4-2.8 7.7-7 9.6-4.2-1.9-7-5.2-7-9.6V5.7z"/><path class="si-pt" d="M8.8 11.9l2.3 2.3 4.1-4.3"/>',
    phone: '<rect x="6.6" y="2.8" width="10.8" height="18.4" rx="2.6"/><path d="M10.4 18.4h3.2"/><circle cx="12" cy="15" r=".9" fill="currentColor" stroke="none"/>',
    chevron: '<path d="M9.2 5.6l6.4 6.4-6.4 6.4"/>',
    stand: '<rect x="2.9" y="3.9" width="18.2" height="12.6" rx="2.9"/><path class="si-pt" d="M12 7.5v2.9l2.1 1.35"/><path d="M8.4 20.2h7.2M12 16.6v3.6"/>',
    timer: '<circle cx="12" cy="13.4" r="7.4"/><path d="M12 9.4v4.1l2.7 1.7M9.6 3.2h4.8M12 3.2v2.8M18.4 7.2l1.5-1.5"/>',
    star: '<path d="M12 3.6l2.55 5.2 5.75.85-4.15 4.05.98 5.7L12 16.7l-5.13 2.7.98-5.7L3.7 9.65l5.75-.85z"/>'
  };
  function uiIco(name, cls) {
    return '<svg class="ui-svg' + (cls ? ' ' + cls : '') + '" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + (SVGS[name] || '') + '</svg>';
  }

  /* ───────────────────────── 저장소 ───────────────────────── */
  var memStore = {};
  var store = {
    lastErr: '',
    get: function (k, d) {
      try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); }
      catch (e) { return memStore.hasOwnProperty(k) ? memStore[k] : d; }
    },
    // 실제 localStorage 저장 성공 여부를 돌려준다(HB-02: 실패를 호출부가 받아야 함)
    set: function (k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); store.lastErr = ''; return true; }
      catch (e) { memStore[k] = v; store.lastErr = (e && (e.name || e.message)) || 'error'; return false; }
    },
    del: function (k) { try { localStorage.removeItem(k); } catch (e) {} delete memStore[k]; }
  };
  function isQuotaErr() { return /quota/i.test(store.lastErr || ''); }
  // 저장 실패를 사용자에게 분명히 알린다(용량 부족이면 원인과 다음 행동까지)
  function notifySaveFail(tail) {
    var q = isQuotaErr();
    toast('⚠️ ' + (q ? '저장 공간이 부족해 ' : '') + (tail || '저장하지') + ' 못했어요' + (q ? ' · 공간을 비우고 다시 시도해 주세요' : ''), null, null, 4200);
  }
  function sget(k, d) { try { var v = sessionStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }
  function sset(k, v) { try { sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  var K = {
    ui: 'hb:ui:v1', settings: 'hb:settings:v1', timer: 'hb:timer:v1', custom: 'hb:customphrases:v1',
    recs: 'hb:recs:v1', fam: 'hb:fam:v1', sets: 'hb:sets:v1', weekday: 'hb:rules:weekday:v1', dateRules: 'hb:rules:date:v1',
    cats: 'hb:cats:v1', goals: 'hb:goals:v1', ddays: 'hb:ddays:v1',
    nagPack: 'hb:nagPack',  // v11: 선택한 52종 말투 팩 id (기존 말투는 hb:settings:v1 의 tone 그대로 · hb:nagStyle 이라는 옛 키는 건드리지 않는다)
    customVoices: 'hb:customVoices:v1',  // v13.3: 내 목소리(직접 녹음) 슬롯 목록 [{ id, name, emoji, desc, createdAt }]
    customVoice: 'hb:nagCustomVoice',    // v13.3: 선택한 내 목소리 id (기본 4말투·52종 팩과 분리)
    sched: function (mode) { return 'hb:sched:v1:' + mode; },
    log: function (mode, date) { return 'hb:log:v1:' + mode + ':' + date; },
    fired: function (mode, date) { return 'hb:fired:v1:' + mode + ':' + date; },
    stats: function (date) { return 'hb:stats:v1:' + date; },
    todos: function (date) { return 'hb:todos:v1:' + date; },
    todosOpen: 'hb:todosOpen:v1',
    review: function (date) { return 'hb:review:v1:' + date; },
    alarmControl: 'hb:alarmControl:v1',  // v13.4: 알람·스케줄 퀵 제어 { mode, scope, until, lockWithGate }
    pausedDates: 'hb:pausedDates:v1'     // v13.4: 스케줄 일시중지(쉬는 날) 날짜 목록 — 통계 누락 감점 제외용
  };

  /* ═════════ v8: 일과 세트 목록(기본 4 + 사용자 세트) · 요일/날짜 규칙 ═════════
     기존 기본 세트(homeschool·vacation·semester·weekend)의 id·저장 키(hb:sched:v1:<id>)·일과는 그대로다.
     커스텀 세트도 같은 저장 키를 쓰고, 목록은 hb:sets:v1 에 둔다. */
  function cloneSet(s) { return { id: s.id, name: s.name, emoji: s.emoji, builtin: !!s.builtin }; }
  function builtinSets() { return MODES.map(function (m) { return { id: m.id, name: m.name, emoji: m.emoji, builtin: true }; }); }
  function sanitizeSets(arr) {
    var out = [], seen = {};
    (arr || []).forEach(function (s) {
      if (!s || typeof s !== 'object') return;
      var id = String(s.id || '').trim();
      if (!id || seen[id]) return;
      var name = String(s.name || '').trim().slice(0, 24) || '이름 없는 세트';
      var emoji = String(s.emoji || '🗂️').trim().slice(0, 4) || '🗂️';
      seen[id] = 1;
      out.push({ id: id, name: name, emoji: emoji, builtin: !!s.builtin });
    });
    return out;
  }
  function loadSets() {
    var saved = store.get(K.sets, null);
    if (saved && Array.isArray(saved.sets)) {
      var ss = sanitizeSets(saved.sets);
      if (ss.length) return ss;
    }
    return builtinSets();
  }
  var SETS = loadSets();
  function syncModes() {
    MODES.length = 0;
    Object.keys(MODE_MAP).forEach(function (k) { delete MODE_MAP[k]; });
    SETS.forEach(function (s) {
      var m = { id: s.id, name: s.name, emoji: s.emoji, builtin: !!s.builtin };
      MODES.push(m);
      MODE_MAP[s.id] = m;
    });
  }
  syncModes();
  function getSets() { return SETS.map(cloneSet); }
  function setById(id) { for (var i = 0; i < SETS.length; i++) if (SETS[i].id === id) return SETS[i]; return null; }
  function newSetId() { var id; do { id = 'set-' + Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36); } while (MODE_MAP[id]); return id; }
  function getWeekdayRules() { var r = store.get(K.weekday, {}); return (r && typeof r === 'object' && !Array.isArray(r)) ? r : {}; }
  function getDateRules() { var r = store.get(K.dateRules, {}); return (r && typeof r === 'object' && !Array.isArray(r)) ? r : {}; }
  function ruleForDate(d) {
    d = d || new Date();
    var dr = getDateRules(), wr = getWeekdayRules();
    var dk = dateKey(d), dw = String(d.getDay());
    if (dr[dk] && setById(dr[dk])) return { setId: dr[dk], source: 'date', key: dk };
    if (wr[dw] && setById(wr[dw])) return { setId: wr[dw], source: 'weekday', dow: d.getDay() };
    return { setId: null, source: 'none' };
  }
  var WK_SHORT = ['일', '월', '화', '수', '목', '금', '토'];

  /* ═════════ v9: 과목·종류 태그(hb:cats:v1) — 기본 10과목 + 내가 만든 과목 ═════════
     블록의 b.tag 는 과목 이름(String)이고, 이름은 겹치지 않게 관리한다.
     이름을 바꾸거나 지우면 모든 세트의 일정에서 그 이름을 쓰는 블록도 함께 옮긴다(생활로 안전 폴백). */
  var CAT_PALETTE = [
    { color: '#F0643C', soft: '#FDECE4', label: '주황' },
    { color: '#3F7BD9', soft: '#E8F0FC', label: '파랑' },
    { color: '#16957F', soft: '#E0F4F0', label: '청록' },
    { color: '#A6723A', soft: '#F6ECDF', label: '갈색' },
    { color: '#2B9BB5', soft: '#E2F3F8', label: '하늘' },
    { color: '#D45C9A', soft: '#FBE6F0', label: '분홍' },
    { color: '#4E9E5B', soft: '#E6F4E8', label: '초록' },
    { color: '#8A63D2', soft: '#F0E8FB', label: '보라' },
    { color: '#DF9A22', soft: '#FCF1DA', label: '노랑' },
    { color: '#6C7B8A', soft: '#EDF0F4', label: '회색' }
  ];
  function catSoftOf(color) {
    var c = String(color || '').toLowerCase();
    for (var i = 0; i < CAT_PALETTE.length; i++) if (CAT_PALETTE[i].color.toLowerCase() === c) return CAT_PALETTE[i].soft;
    return '#EDF0F4';
  }
  function cloneCat(t) {
    return { id: String(t.id || ''), name: String(t.name || ''), color: String(t.color || '#6C7B8A'), soft: String(t.soft || catSoftOf(t.color)), emoji: String(t.emoji || '🏷️'), study: t.study !== false, builtin: !!t.builtin };
  }
  var BUILTIN_CATS = TAGS.map(function (t) { return cloneCat(Object.assign({ builtin: true }, t)); });
  function sanitizeCats(arr) {
    var out = [], seen = {}, seenId = {};
    (arr || []).forEach(function (c) {
      if (!c || typeof c !== 'object') return;
      var name = String(c.name || '').trim().slice(0, 12);
      if (!name || seen[name]) return;
      var id = String(c.id || '').trim() || ('cat-' + name);
      if (seenId[id]) id = id + '-' + out.length;
      var color = /^#[0-9a-fA-F]{6}$/.test(String(c.color || '')) ? c.color : '#6C7B8A';
      seen[name] = 1; seenId[id] = 1;
      out.push({ id: id, name: name, color: color, soft: String(c.soft || catSoftOf(color)), emoji: String(c.emoji || '🏷️').trim().slice(0, 4) || '🏷️', study: c.study !== false, builtin: !!c.builtin });
    });
    return out;
  }
  function applyCatList(list) {
    TAGS.length = 0;
    list.forEach(function (c) { TAGS.push(c); });
    Object.keys(TAG_MAP).forEach(function (k) { delete TAG_MAP[k]; });
    TAGS.forEach(function (t) { TAG_MAP[t.name] = t; });
  }
  (function loadCatsOnBoot() {
    var saved = store.get(K.cats, null);
    var list = (saved && Array.isArray(saved.cats)) ? sanitizeCats(saved.cats) : [];
    if (!list.length) list = BUILTIN_CATS.map(cloneCat);
    applyCatList(list);
  })();
  function getCats() { return TAGS.map(cloneCat); }
  function saveCatList() { return store.set(K.cats, { version: 1, cats: TAGS.map(cloneCat) }); }
  function catInUseCount(name) {
    var n = 0;
    SETS.forEach(function (s) { (store.get(K.sched(s.id), null) || []).forEach(function (b) { if (b && b.tag === name) n++; }); });
    return n;
  }
  function migrateCatInSets(oldName, newName) {
    var moved = 0;
    SETS.forEach(function (s) {
      var arr = store.get(K.sched(s.id), null);
      if (!Array.isArray(arr)) return;
      var touched = false;
      arr.forEach(function (b) { if (b && b.tag === oldName) { b.tag = newName; moved++; touched = true; } });
      if (touched) store.set(K.sched(s.id), arr);
    });
    return moved;
  }
  function catFallbackName(cat) {
    if (cat.name === '생활') { for (var i = 0; i < TAGS.length; i++) if (TAGS[i].id !== cat.id) return TAGS[i].name; }
    if (TAG_MAP['생활']) return '생활';
    for (var j = 0; j < TAGS.length; j++) if (TAGS[j].id !== cat.id) return TAGS[j].name;
    return cat.name;
  }
  function addCat(name, emoji, color, study) {
    name = String(name || '').trim().slice(0, 12);
    if (!name) return { ok: false, err: '과목 이름을 적어 주세요' };
    if (TAG_MAP[name]) return { ok: false, err: '같은 이름의 과목이 이미 있어요' };
    var col = /^#[0-9a-fA-F]{6}$/.test(String(color || '')) ? color : CAT_PALETTE[0].color;
    var id = 'cat-' + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36);
    var cat = { id: id, name: name, color: col, soft: catSoftOf(col), emoji: String(emoji || '🏷️').trim().slice(0, 4) || '🏷️', study: study !== false, builtin: false };
    TAGS.push(cat); TAG_MAP[name] = cat;
    if (!saveCatList()) { TAGS.pop(); delete TAG_MAP[name]; return { ok: false, err: '저장 공간이 부족해 과목을 저장하지 못했어요' }; }
    return { ok: true, cat: cat };
  }
  function updateCat(id, name, emoji, color, study) {
    var cat = null, idx = -1;
    for (var i = 0; i < TAGS.length; i++) if (TAGS[i].id === id) { cat = TAGS[i]; idx = i; }
    if (!cat) return { ok: false, err: '과목을 찾지 못했어요' };
    name = String(name || '').trim().slice(0, 12);
    if (!name) return { ok: false, err: '과목 이름을 적어 주세요' };
    if (name !== cat.name && TAG_MAP[name]) return { ok: false, err: '같은 이름의 과목이 이미 있어요' };
    var prev = cloneCat(cat), oldName = cat.name;
    var col = /^#[0-9a-fA-F]{6}$/.test(String(color || '')) ? color : cat.color;
    cat.name = name; cat.emoji = String(emoji || '🏷️').trim().slice(0, 4) || '🏷️'; cat.color = col; cat.soft = catSoftOf(col); cat.study = study !== false;
    if (oldName !== name) { delete TAG_MAP[oldName]; TAG_MAP[name] = cat; }
    if (!saveCatList()) {
      TAGS[idx] = prev; prev.name = oldName; delete TAG_MAP[name]; TAG_MAP[oldName] = prev;
      return { ok: false, err: '저장 공간이 부족해 과목을 저장하지 못했어요' };
    }
    var moved = (oldName !== name) ? migrateCatInSets(oldName, name) : 0;
    return { ok: true, moved: moved };
  }
  function deleteCat(id) {
    if (TAGS.length <= 1) return { ok: false, err: '과목은 하나 이상 남아 있어야 해요' };
    var cat = null, idx = -1;
    for (var i = 0; i < TAGS.length; i++) if (TAGS[i].id === id) { cat = TAGS[i]; idx = i; }
    if (!cat) return { ok: false, err: '과목을 찾지 못했어요' };
    var fallback = catFallbackName(cat);
    var moved = migrateCatInSets(cat.name, fallback);
    TAGS.splice(idx, 1); delete TAG_MAP[cat.name];
    if (!saveCatList()) {
      TAGS.splice(idx, 0, cat); TAG_MAP[cat.name] = cat;
      return { ok: false, err: '저장 공간이 부족해 과목을 삭제하지 못했어요' };
    }
    return { ok: true, moved: moved, fallback: fallback };
  }

  var UI = store.get(K.ui, { mode: 'homeschool', view: 'cards', standTheme: 'black' });
  if (!MODE_MAP[UI.mode]) UI.mode = SETS.length ? SETS[0].id : 'homeschool';
  UI.view = 'cards';  // v13: 오늘 탭은 항상 카드 목록(스포트라이트) · 시간표 막대는 편집 탭
  if (UI.standTheme !== 'day') UI.standTheme = 'black';
  if (UI.timeFmt !== '12') UI.timeFmt = '24';  // 대기화면·상단 헤더 현재 시각: '24'(기본) 또는 '12'(오전·오후)
  if (UI.timerMode !== 'manual') UI.timerMode = 'real';  // v12: 타이머 기본 = 'real'(원래 시간 · 실제 시계 동기화) / 'manual'(내 타이머)
  var V13_TABS = ['schedule', 'timer', 'edit', 'nag', 'family', 'stand'];
  var bootTab = sget('hb:tab', 'schedule');
  if (bootTab === 'today') bootTab = 'schedule';
  if (bootTab === 'stand' || V13_TABS.indexOf(bootTab) < 0) bootTab = 'schedule';  // v13: 대기화면은 탭이 아니라 모드
  var S = { tab: bootTab, mode: UI.mode, view: 'cards', nagCat: 'auto', wakeWanted: false, modeSource: 'manual', editSeg: (sget('hb:editSeg', 'menu') === 'bar' ? 'bar' : 'menu'), standReturn: 'schedule' };
  // 앱을 열 때: 특정 날짜 예약 > 요일별 배정 > 수동 선택 세트 순으로 오늘 세트를 정한다
  (function ruleModeOnLoad() {
    var rr = ruleForDate(new Date());
    if (rr.setId) { S.mode = rr.setId; UI.mode = rr.setId; S.modeSource = rr.source; }
  })();
  var settings = Object.assign({ tone: 'coach', ripple: true, autoAlarm: true }, store.get(K.settings, {}));
  if (!TONE_MAP[settings.tone]) settings.tone = 'coach';
  function saveSettings() { store.set(K.settings, settings); famSnapSoon(); }
  function saveUI() { UI.mode = S.mode; UI.view = S.view; store.set(K.ui, UI); }

  /* ═════════════ v13.4: 알람 · 스케줄 퀵 제어 ═════════════
     hb:alarmControl:v1 = { mode: 'normal'|'mute'|'pause', scope: 'block'|'today'|'tomorrow'|'date'|'manual', until: ISO|null, lockWithGate: boolean }
       · normal : 스케줄·타이머·소리·진동·꺼진 화면 알람 모두 작동
       · mute   : 스케줄·타이머는 그대로 흐르고 소리·TTS·진동·예약 알람만 조용히 (알림 배너는 조용히 표시)
       · pause  : 쉬는 날 — 자동 알람·잔소리·진행 알림·예약 알람 정지 + 통계 누락 감점 정지
       · until  : 이 시각이 되면 자동으로 normal 복귀 (null = 직접 다시 켤 때까지)
       · lockWithGate : 켜면 mute/pause 로 바꿀 때 openGate() 보호자 확인을 거친다(기본 OFF) */
  function loadAlarmControl() {
    var a = store.get(K.alarmControl, null);
    var out = { mode: 'normal', scope: 'manual', until: null, lockWithGate: false };
    if (a && typeof a === 'object' && !Array.isArray(a)) {
      if (a.mode === 'mute' || a.mode === 'pause' || a.mode === 'normal') out.mode = a.mode;
      if (['block', 'today', 'tomorrow', 'date', 'manual'].indexOf(a.scope) >= 0) out.scope = a.scope;
      if (typeof a.until === 'string' && isFinite(Date.parse(a.until))) out.until = a.until;
      out.lockWithGate = !!a.lockWithGate;
    }
    if (out.mode === 'normal') { out.scope = 'manual'; out.until = null; }
    return out;
  }
  var ACTL = loadAlarmControl();
  var acSheetDate = '';
  function saveAlarmControl() { return store.set(K.alarmControl, ACTL); }
  function actlExpired() {
    if (ACTL.mode === 'normal' || !ACTL.until) return false;
    var u = Date.parse(ACTL.until);
    return isFinite(u) && Date.now() >= u;
  }
  function acMode() { return ACTL.mode; }
  function acMuted() { return ACTL.mode === 'mute'; }
  function acPaused() { return ACTL.mode === 'pause'; }
  function acStateLabel(m) {
    m = m || ACTL.mode;
    return m === 'mute' ? '알람 소리만 끔' : (m === 'pause' ? '스케줄 일시중지' : '정상');
  }
  // 쉬는 날 마지막 날짜(YYYY-MM-DD). 직접 다시 켤 때까지면 오늘.
  function acEndDate() {
    if (ACTL.mode === 'normal') return '';
    if (!ACTL.until) return dateKey();
    var u = Date.parse(ACTL.until);
    if (!isFinite(u)) return dateKey();
    return dateKey(new Date(u - 1000));
  }
  function acUntilShort() {
    if (ACTL.mode === 'normal') return '';
    if (!ACTL.until) return '직접 켤 때까지';
    return fmtMD(acEndDate()) + '까지';
  }
  function acPeriodText() {
    if (ACTL.mode === 'normal') return '스케줄·타이머·소리·진동·꺼진 화면 알람 모두 작동해요';
    if (!ACTL.until) return ACTL.mode === 'mute' ? '직접 다시 켤 때까지 소리를 꺼 둬요' : '직접 다시 켤 때까지 쉬어요 · 다시 켜기를 누르면 바로 돌아와요';
    var endMs = Date.parse(ACTL.until), endD = new Date(endMs);
    var endHm = pad(endD.getHours()) + ':' + pad(endD.getMinutes());
    if (ACTL.mode === 'mute') {
      if (ACTL.scope === 'block') {
        var sched = getSched(S.mode), nm = nowMins(), i = activeIndex(sched, nm);
        var bt = i >= 0 ? sched[i].title : '지금 블록';
        return '지금 블록(' + bt + ') 끝 ' + endHm + '까지 조용히';
      }
      return '오늘 하루 · 내일 ' + endHm + '에 자동으로 다시 켜져요';
    }
    if (ACTL.scope === 'today') return '오늘 하루 쉬기 · 내일 ' + endHm + '부터 다시 시작해요';
    if (ACTL.scope === 'tomorrow') return '내일까지 쉬기 · ' + (endD.getMonth() + 1) + '월 ' + endD.getDate() + '일 ' + endHm + '부터 다시 시작해요';
    var ed = parseDateStr(acEndDate());
    return fmtMD(acEndDate()) + (ed ? ' (' + WK_SHORT[ed.getDay()] + ')' : '') + '까지 쉬기 · ' + (endD.getMonth() + 1) + '월 ' + endD.getDate() + '일 ' + endHm + '부터 다시 시작해요';
  }
  function getPausedDates() {
    var a = store.get(K.pausedDates, []);
    if (!Array.isArray(a)) return [];
    return a.filter(function (x) { return typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x); });
  }
  function markPausedDate(ds) {
    ds = ds || dateKey();
    var l = getPausedDates();
    if (l.indexOf(ds) >= 0) return;
    l.push(ds); l.sort();
    if (l.length > 500) l = l.slice(l.length - 500);
    store.set(K.pausedDates, l);
  }
  function markPausedRange(now, untilIso) {
    now = now || new Date();
    var endDs = dateKey(now);
    if (untilIso) { var u = Date.parse(untilIso); if (isFinite(u)) endDs = dateKey(new Date(u - 1000)); }
    var cur = dateKey(now), guard = 0;
    while (cur <= endDs && guard++ < 400) {
      markPausedDate(cur);
      var pp = parseDateStr(cur); if (!pp) break;
      cur = dateKey(dateAdd(pp, 1));
    }
  }
  function unmarkPausedFrom(ds) {
    ds = ds || dateKey();
    var l = getPausedDates();
    var out = l.filter(function (x) { return x < ds; });
    if (out.length !== l.length) store.set(K.pausedDates, out);
  }
  function isPausedDate(ds) { return getPausedDates().indexOf(ds) >= 0; }
  // 지금 진행 중인 블록이 끝나는 시각(ms). 진행 중인 블록이 없으면 0.
  function acBlockEndMs(now) {
    now = now || new Date();
    var sched = getSched(S.mode); if (!sched.length) return 0;
    var nm = nowMins(now), i = activeIndex(sched, nm);
    if (i < 0) return 0;
    var b = sched[i], endD = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    endD.setMinutes(endD.getMinutes() + b.start + b.dur);
    return endD.getTime();
  }
  function setAlarmControl(mode, scope, dateStr) {
    var now = new Date(), msg = '';
    if (mode === 'normal') {
      ACTL.mode = 'normal'; ACTL.scope = 'manual'; ACTL.until = null;
      unmarkPausedFrom(dateKey(now));  // 오늘(과 앞으로의 날)은 다시 정상 — 지나간 쉬는 날 기록만 남긴다
      msg = '알람과 스케줄을 정상으로 되돌렸어요';
    } else if (mode === 'mute') {
      ACTL.mode = 'mute';
      if (scope === 'block') {
        var endMs = acBlockEndMs(now);
        if (endMs && endMs > Date.now()) { ACTL.scope = 'block'; ACTL.until = new Date(endMs).toISOString(); msg = '지금 블록이 끝날 때까지 알람 소리를 꺼 둘게요'; }
        else { scope = 'today'; msg = '지금 진행 중인 블록이 없어 오늘 하루로 맞췄어요'; }
      }
      if (scope === 'today') { ACTL.scope = 'today'; ACTL.until = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1).toISOString(); msg = msg || '오늘 하루 알람 소리만 꺼 둘게요'; }
      else if (scope === 'manual') { ACTL.scope = 'manual'; ACTL.until = null; msg = '다시 켤 때까지 알람 소리를 꺼 둘게요'; }
    } else if (mode === 'pause') {
      ACTL.mode = 'pause';
      if (scope === 'today') { ACTL.scope = 'today'; ACTL.until = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1).toISOString(); msg = '오늘 하루는 쉬는 날 — 스케줄을 멈췄어요'; }
      else if (scope === 'tomorrow') { ACTL.scope = 'tomorrow'; ACTL.until = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 2).toISOString(); msg = '내일까지 쉬는 날 — 스케줄을 멈췄어요'; }
      else if (scope === 'date') {
        var p = parseDateStr(dateStr || acSheetDate) || parseDateStr(dateKey(now));
        var todayP = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        if (dayDiff(todayP, p) < 0) { toast('오늘이나 그 이후 날짜를 골라 주세요', null, null, 2400); return; }
        var endD = new Date(p.getFullYear(), p.getMonth(), p.getDate() + 1);
        ACTL.scope = 'date'; ACTL.until = endD.toISOString();
        msg = fmtMD(dateKey(p)) + '까지 쉬는 날 — 스케줄을 멈췄어요';
      } else { ACTL.scope = 'manual'; ACTL.until = null; msg = '다시 켤 때까지 스케줄을 멈췄어요'; }
      markPausedRange(now, ACTL.until);
    } else return;
    if (!saveAlarmControl()) notifySaveFail('알람·스케줄 설정을 저장하지');
    applyAlarmControl();
    if (msg) toast(msg, null, null, 2800);
  }
  function resumeAlarmControl() { setAlarmControl('normal'); }
  function paintAlarmQuickBtn() {
    var b = $('#alarmQuickBtn'); if (!b) return;
    b.dataset.acState = ACTL.mode;
    var lbl = '알람·스케줄 퀵 제어 — ' + acStateLabel() + (ACTL.mode !== 'normal' ? ' · ' + acUntilShort() : '');
    b.setAttribute('aria-label', lbl); b.title = lbl;
  }
  function applyAlarmControl() {
    paintAlarmQuickBtn();
    try { document.body.classList.toggle('ac-paused-on', acPaused()); } catch (e) {}
    if (S.tab === 'schedule') {
      pendingCenter = acPaused() ? '' : 'auto';
      renderSchedule();
      if (acPaused()) { setTimeout(function () { try { centerSeq += 1; window.scrollTo(0, 0); updateJumpBtn(); } catch (e) {} }, 40); }
    }
    else if (S.tab === 'stand') renderStand();
    else if (S.tab === 'timer') renderTimer();
    if (isModalOpen('alarmctl')) refreshModal();
    try { window.dispatchEvent(new CustomEvent('hb-alarm-control')); } catch (e) {}
  }
  function actlSyncExpiry() {
    if (!actlExpired()) return false;
    ACTL.mode = 'normal'; ACTL.scope = 'manual'; ACTL.until = null;
    saveAlarmControl();
    applyAlarmControl();
    return true;
  }
  function pauseBannerHTML() {
    if (!acPaused()) return '';
    return '<div class="ac-banner" id="acPauseBanner" role="status">' +
      '<span class="ac-banner-ico" aria-hidden="true">' + uiIco('pauseBars') + '</span>' +
      '<span class="ac-banner-main"><b>쉬는 날 · 스케줄 일시중지 중</b><small>' + esc(acPeriodText()) + '</small></span>' +
      '<button type="button" class="ac-banner-btn" id="acResumeBtn">다시 켜기</button></div>';
  }

  /* ───────────────────────── 일정 데이터 ───────────────────────── */
  function blocksFrom(list, prefix) {
    return list.map(function (b, i) {
      return { id: prefix + '-' + (i + 1), start: b.start, dur: b.dur, title: b.title, tag: b.tag, link: b.link || '', memo: b.memo || '' };
    });
  }
  function defaultSched(mode) {
    var d = MODE_DEFAULT[mode];
    if (!d) return [];  // 커스텀 세트: 새 세트는 빈 일과에서 시작한다
    return blocksFrom(d.blocks, (mode || 'homeschool') + '-def');
  }
  function getSched(mode) {
    mode = mode || S.mode;
    var arr = store.get(K.sched(mode), null);
    if (!Array.isArray(arr)) { arr = defaultSched(mode); store.set(K.sched(mode), arr); }
    // 항상 시작 시각 순으로 돌려준다(같은 시작 시각은 원래 차례 유지) — HB-06 시간순·빈 구간 계산의 기준
    return arr.map(function (b, i) { return { b: Object.assign({}, b), i: i }; })
      .sort(function (x, y) { return (x.b.start - y.b.start) || (x.i - y.i); })
      .map(function (x) { return x.b; });
  }
  function saveSched(mode, arr) {
    var ok = store.set(K.sched(mode || S.mode), arr);
    if (ok) famSnapSoon();
    return ok;
  }
  function getLog(mode, date) { return store.get(K.log(mode || S.mode, date || dateKey()), {}); }
  function saveLog(mode, date, obj) {
    var ok = store.set(K.log(mode || S.mode, date || dateKey()), obj);
    if (ok) famSnapSoon();
    return ok;
  }
  function getTimer() { return store.get(K.timer, null); }
  function saveTimer(t) {
    var ok;
    if (t) ok = store.set(K.timer, t); else { store.del(K.timer); ok = true; }
    if (ok) famSnapSoon();
    return ok;
  }

  /* ───────────────────────── 시간 계산 ───────────────────────── */
  function coversNow(b, nm) {
    var s = b.start, e = s + b.dur;
    if (e <= 1440) return nm >= s && nm < e;
    return nm >= s || nm < (e - 1440);
  }
  function activeIndex(sched, nm) {
    for (var i = 0; i < sched.length; i++) if (coversNow(sched[i], nm)) return i;
    return -1;
  }
  function blockProgress(b, nm) {
    var s = b.start, e = s + b.dur, el;
    if (e <= 1440) el = nm - s;
    else el = (nm >= s) ? (nm - s) : (1440 - s + nm);
    el = clamp(el, 0, b.dur);
    return { elapsed: el, remaining: b.dur - el };
  }
  // 다음 블록 안내. 같은 시각에 함께 진행 중인(지금) 블록은 '다음'에서 건너뛰고(HB-05),
  // '내일/오늘'은 목록을 한 바퀴 돌았는지가 아니라 실제 날짜로 판단한다(HB-03).
  function nextOf(sched, idx, nm) {
    if (!sched.length || idx < 0) return null;
    nm = (nm == null) ? nowMins() : nm;
    var n = sched.length;
    for (var step = 1; step <= n; step++) {
      var j = (idx + step) % n;
      var b = sched[j];
      var wrapped = (idx + step) >= n;
      if (j === idx) return { block: b, tomorrow: b.start <= nm, wrapped: true };
      if (coversNow(b, nm)) continue;  // 지금 함께 진행 중인 병렬 블록은 다음이 아님
      if (wrapped) return { block: b, tomorrow: b.start <= nm, wrapped: true };
      return { block: b, tomorrow: false, wrapped: false };
    }
    return null;
  }
  function nextWhenTxt(nx) { return nx ? (nx.tomorrow ? ' (내일)' : (nx.wrapped ? ' (오늘)' : '')) : ''; }
  function currentInfo(sched, nm) {
    if (!sched.length) return { state: 'empty' };
    var idx = activeIndex(sched, nm);
    if (idx >= 0) {
      var b = sched[idx], p = blockProgress(b, nm);
      var actives = [];
      for (var a = 0; a < sched.length; a++) if (coversNow(sched[a], nm)) actives.push(sched[a]);
      return { state: 'active', block: b, index: idx, elapsed: p.elapsed, remaining: p.remaining, actives: actives, next: nextOf(sched, idx, nm) };
    }
    var ni = -1;
    for (var i = 0; i < sched.length; i++) { if (sched[i].start > nm) { ni = i; break; } }
    if (ni >= 0) {
      var ended = sched.some(function (x) { return blockEnd(x) <= nm; });
      return { state: ended ? 'gap' : 'before', block: sched[ni], index: ni, until: sched[ni].start - nm, next: nextOf(sched, ni, nm) };
    }
    return { state: 'done', next: nextOf(sched, sched.length - 1, nm) };
  }

  /* ───────────────────────── 토스트 · 모달 ───────────────────────── */
  var toastTimer = 0;
  // act2는 두 번째 버튼(선택): { label, fn }
  function toast(msg, actLabel, actFn, ms, act2) {
    var el = $('#toast'), btn = $('#toastAct'), btn2 = $('#toastAct2');
    $('#toastMsg').textContent = msg;
    if (actLabel && actFn) {
      btn.hidden = false; btn.textContent = actLabel;
      btn.onclick = function () { hideToast(); try { actFn(); } catch (e) {} };
    } else { btn.hidden = true; btn.onclick = null; }
    if (btn2) {
      if (act2 && act2.label && act2.fn) {
        btn2.hidden = false; btn2.textContent = act2.label;
        btn2.onclick = function () { hideToast(); try { act2.fn(); } catch (e) {} };
      } else { btn2.hidden = true; btn2.onclick = null; }
    }
    el.classList.toggle('two-act', !!(act2 && act2.label && act2.fn && actLabel && actFn));
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, ms || 5200);
  }
  function hideToast() { $('#toast').classList.remove('show'); }

  var modalStack = [];
  function paintModal() {
    var root = $('#modalRoot');
    if (!modalStack.length) { root.classList.remove('open'); root.innerHTML = ''; document.body.classList.remove('modal-open'); navSync(); return; }
    var top = modalStack[modalStack.length - 1];
    root.classList.add('open'); document.body.classList.add('modal-open');
    root.innerHTML = '<div class="sheet-backdrop" data-mclose="1"></div>' +
      '<div class="sheet ' + (top.cls || '') + '" role="dialog" aria-modal="true">' + top.html() + '</div>';
    if (top.bind) top.bind(root);
    navSync();
  }
  function pushModal(obj) { modalStack.push(obj); paintModal(); }
  function popModal() { var m = modalStack.pop(); if (m && m.onClose) { try { m.onClose(); } catch (e) {} } paintModal(); }
  function closeAllModals() {
    while (modalStack.length) { var m = modalStack.pop(); if (m && m.onClose) { try { m.onClose(); } catch (e) {} } }
    paintModal();
  }
  function refreshModal() { paintModal(); }
  function isModalOpen(id) { return modalStack.some(function (m) { return m.id === id; }); }

  /* ───────────────────────── 폰 뒤로가기 (안드로이드 시스템 back) ─────────────────────────
     화면 겹마다(열린 모달·바텀시트 1개씩, 일정 외 탭 1, 시간표 막대 보기 1) history 항목을 하나씩 쌓고,
     popstate(뒤로가기)가 오면 맨 위 겹 하나만 닫는다.
       · 모달·시트가 여러 개 겹쳐 있으면 맨 위 것부터 하나씩 닫힘
       · 모달이 없고 탭이 타이머·잔소리·가족·대기화면이면 → 일정 탭
       · 일정 탭 + 시간표 막대 보기이면 → 카드 목록 보기
       · 루트(일정 · 카드 목록): 한 번 누르면 “한 번 더 누르면 종료돼요” 안내 후 2초 안에 다시 누를 때만 앱을 벗어난다
     프로그램으로 모달을 닫거나 탭을 바꿀 때는 navDrop → history.go(-n) + navSkip 으로 popstate 를 무시한다. */
  var NAV_MAX = 12;
  var navDepth = 0, navSkip = 0, navBusy = false, rootExitAt = 0, navRootTimer = 0;
  // v13.2: 탭 전환 시 history.go(-n) 가 예전 스크롤 위치를 되살려 스포트라이트 정중앙을 망가뜨리지 않게 수동 관리
  try { if ('scrollRestoration' in history) history.scrollRestoration = 'manual'; } catch (e) {}
  try {
    var navSt = history.state;
    if (navSt && typeof navSt.hbNav === 'number' && navSt.hbNav > 0 && navSt.hbNav <= NAV_MAX) navDepth = navSt.hbNav;
  } catch (e) {}
  function navLayers() {
    var n = modalStack.length;
    if (S.tab !== 'schedule') n += 1;   // 타이머 · 편집 · 잔소리 · 가족 · 대기화면 모드
    return n;
  }
  function navPush() {
    if (navDepth >= NAV_MAX) return;
    navDepth += 1;
    try { history.pushState({ hbNav: navDepth }, ''); } catch (e) {}
  }
  function navDrop(n) {
    n = Math.min(n || 1, navDepth);
    if (n <= 0) return;
    navDepth -= n; navSkip += 1;
    try { history.go(-n); } catch (e) { navSkip = Math.max(0, navSkip - 1); }
  }
  function navSyncNow() {
    var want = Math.min(navLayers() + 1, NAV_MAX);  // +1 = 루트 보호 센티넬
    if (want > navDepth) { while (navDepth < want) navPush(); }
    else if (want < navDepth) navDrop(navDepth - want);
  }
  function navSync() {
    if (navBusy) return; navBusy = true;
    var run = function () { navBusy = false; try { navSyncNow(); } catch (e) {} };
    if (window.Promise) Promise.resolve().then(run); else setTimeout(run, 0);
  }
  function navCloseTop() {
    if (modalStack.length) { popModal(); return true; }
    if (S.tab !== 'schedule') { switchTab('schedule'); return true; }
    return false;
  }
  function navRootBack() {
    var now = Date.now();
    if (rootExitAt && now <= rootExitAt) {
      rootExitAt = 0;
      clearTimeout(navRootTimer);
      // 두 번째 뒤로가기: 앱 밖으로. 브라우저 탭이면 이전 페이지로 나가고,
      // 설치 PWA 에서 더 이전 항목이 없으면 history.back() 이 아무 일도 하지 않아 루트에 그대로 머문다.
      try { history.back(); } catch (e) {}
      return;
    }
    rootExitAt = now + 2000;
    navPush();  // 루트 보호 센티넬을 다시 밀어 둔다
    toast('한 번 더 누르면 종료돼요', null, null, 2000);
    clearTimeout(navRootTimer);
    navRootTimer = setTimeout(function () { rootExitAt = 0; }, 2100);
  }
  window.addEventListener('popstate', function () {
    if (navSkip > 0) { navSkip -= 1; return; }
    if (navDepth > 0) navDepth -= 1;
    if (navLayers() > 0) {
      navCloseTop();   // 겹 하나만 닫힘 (히스토리 조작 없음 → 남은 깊이 그대로)
      navSyncNow();
    } else {
      navRootBack();
    }
  });
  navSync();

  /* ───────────────────────── 실행 취소(Undo) — 여러 단계 스택 ───────────────────────── */
  // 바뀌기 전 일정 스냅샷을 최대 20단계까지 쌓아 두고, 일정 화면의 상시 ‘↩️ 되돌리기’ 버튼과
  // 토스트의 [되돌리기]로 최근 것부터 하나씩 되돌린다.
  var UNDO_MAX = 20;
  var undoStack = [];
  function pushUndo(label, mode, schedBefore) {
    undoStack.push({ label: label, mode: mode, sched: schedBefore });
    while (undoStack.length > UNDO_MAX) undoStack.shift();
    updateUndoBtn();
  }
  function undoCount() { return undoStack.length; }
  function doUndo() {
    if (!undoStack.length) return;
    var u = undoStack[undoStack.length - 1];
    var restored = u.sched.map(function (b) { return Object.assign({}, b); });
    if (!saveSched(u.mode, restored)) { notifySaveFail('되돌리지'); return; }  // 저장 실패 시 되돌리기 단계 유지
    undoStack.pop();
    if (u.mode === S.mode || S.tab === 'family' || S.tab === 'edit') { renderTab(); }
    updateUndoBtn();
    toast('되돌렸어요 · ' + u.label, null, null, 2800);
  }
  function updateUndoBtn() {
    var b = document.getElementById('undoBtn');
    if (!b) return;
    var n = undoStack.length;
    b.disabled = n === 0;
    b.classList.toggle('has-undo', n > 0);
    b.setAttribute('aria-label', n ? ('되돌리기 — ' + n + '단계 남음') : '되돌리기 — 되돌릴 내용 없음');
    var c = b.querySelector('.undo-count');
    if (c) { c.hidden = n < 2; c.textContent = n > 1 ? String(n) : ''; }
  }
  function undoToast(msg, act2) { toast(msg, '되돌리기', doUndo, 7000, act2 || null); }

  /* ───────────────────────── 헤더 · 탭바 ───────────────────────── */
  function renderHeader() {
    var now = new Date();
    var dc = $('#dateChip'); if (dc) dc.textContent = dateKo(now, true);
    var cn = $('#calDateNum'); if (cn) cn.textContent = String(now.getDate());
    paintAlarmQuickBtn();
    updateTopClock(now); updateTopTimer();
  }
  function ruleChipInfo(rr) {
    var today = new Date();
    var rset = rr.setId ? setById(rr.setId) : null;
    // 규칙이 있는데 사용자가 다른 세트를 직접 골라 보고 있는 경우
    if (rset && S.modeSource === 'manual' && S.mode !== rr.setId) return { cls: 'manual', text: '✋ 직접 선택', title: '오늘 규칙: ' + rset.emoji + ' ' + rset.name + ' — 눌러서 규칙으로 돌아가기' };
    if (rr.source === 'date') return { cls: 'date', text: '📅 ' + (today.getMonth() + 1) + '/' + today.getDate() + ' 지정', title: '이 날짜 전용 예약 세트로 열었어요' };
    if (rr.source === 'weekday') return { cls: '', text: '🗓 ' + WK_SHORT[today.getDay()] + '요일 자동', title: WK_SHORT[today.getDay()] + '요일에 배정한 세트로 열었어요' };
    return { cls: 'manual', text: '✋ 직접 선택', title: rset ? ('오늘 규칙: ' + rset.emoji + ' ' + rset.name) : '요일·날짜 규칙 없음 — 세트를 직접 골라요' };
  }
  function setBarHTML() {
    var rr = ruleForDate(new Date());
    var chip = ruleChipInfo(rr);
    var chips = SETS.map(function (s) {
      var on = s.id === S.mode;
      return '<button type="button" class="mode-btn' + (on ? ' active' : '') + '" data-mode="' + esc(s.id) + '" role="tab" aria-selected="' + on + '"><span class="me">' + esc(s.emoji) + '</span>' + esc(s.name) + '</button>';
    }).join('');
    return '<div class="sched-head"><div class="sched-brand">' +
      '<span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="3.2" y="4" width="17.6" height="16" rx="4.4" fill="#FFF7EC"/><rect x="6.4" y="7.2" width="11.2" height="2.8" rx="1.4" fill="#F0643C"/><rect x="6.4" y="11.1" width="8" height="2.8" rx="1.4" fill="#16957F"/><rect x="6.4" y="15" width="9.4" height="2.8" rx="1.4" fill="#7B61D6"/></svg></span>' +
      '<b>잔소리 스케줄러</b><small>초3 수학집중 홈스쿨링</small></div>' +
      '<button type="button" class="rule-chip ' + chip.cls + '" id="ruleChip" title="' + esc(chip.title) + '" aria-label="' + esc(chip.title) + '">' + esc(chip.text) + '</button></div>' +
      '<div class="set-scroll"><div class="mode-row" id="modeRow" role="tablist" aria-label="일과 세트">' + chips +
      '<button type="button" class="set-gear" id="setManageBtn">⚙️ 세트 관리</button></div></div>';
  }
  function bindSetBar() {
    $$('#modeRow .mode-btn').forEach(function (btn) {
      btn.addEventListener('click', function () { if (S.mode !== btn.dataset.mode) switchMode(btn.dataset.mode); });
    });
    var gear = $('#setManageBtn'); if (gear) gear.addEventListener('click', function () { openSetsSheet('sets'); });
    var rc = $('#ruleChip');
    if (rc) rc.addEventListener('click', function () {
      var rr = ruleForDate(new Date());
      if (rr.setId && S.modeSource === 'manual' && S.mode !== rr.setId) { switchMode(rr.setId); return; }
      openSetsSheet(rr.source === 'date' ? 'date' : (rr.source === 'weekday' ? 'weekday' : 'sets'));
    });
  }
  function switchMode(mode) {
    if (!MODE_MAP[mode]) return;
    var rr = ruleForDate(new Date());
    S.mode = mode; saveUI();
    S.modeSource = (rr.setId && rr.setId === mode) ? rr.source : 'manual';
    pendingCenter = 'auto';
    renderHeader(); renderTab();
    var base = MODE_MAP[mode].emoji + ' ' + MODE_MAP[mode].name + ' 일과로 바꿨어요';
    if (S.modeSource === 'manual' && rr.setId && rr.setId !== mode) {
      var rs = setById(rr.setId);
      toast(base + ' · 직접 선택(오늘 규칙은 ' + rs.emoji + ' ' + rs.name + ')', null, null, 2800);
    } else toast(base, null, null, 2400);
    famSnapSoon();
  }
  var TABS = [
    { id: 'schedule', name: '오늘', ico: ICO.cal },
    { id: 'timer', name: '타이머', ico: ICO.timer },
    { id: 'edit', name: '편집', ico: ICO.edit },
    { id: 'nag', name: '잔소리', ico: ICO.nag },
    { id: 'family', name: '가족', ico: ICO.fam }
  ];
  function renderTabbar() {
    var inner = $('#tabbarInner'); if (!inner) return;
    inner.innerHTML = TABS.map(function (t) {
      var on = t.id === S.tab;
      var conn = t.id === 'family' && FAM.connected && FAM.role === 'kid';
      return '<button class="tab-btn' + (on ? ' active' : '') + (conn ? ' connected' : '') + '" data-tab="' + t.id + '" aria-label="' + t.name + '" aria-current="' + (on ? 'page' : 'false') + '">' + t.ico + '<span>' + t.name + '</span><i class="tab-dot"></i></button>';
    }).join('');
    $$('#tabbarInner .tab-btn').forEach(function (btn) {
      btn.addEventListener('click', function () { switchTab(btn.dataset.tab); });
    });
  }
  function switchTab(tab) {
    if (tab === 'today') tab = 'schedule';
    if (V13_TABS.indexOf(tab) < 0) tab = 'schedule';
    if (tab === 'stand' && S.tab !== 'stand' && S.tab !== 'schedule') S.standReturn = S.tab;
    if (tab === 'stand' && S.tab === 'schedule') S.standReturn = 'schedule';
    S.tab = tab; sset('hb:tab', tab === 'stand' ? (S.standReturn || 'schedule') : tab);
    if (tab === 'schedule') pendingCenter = 'auto';
    document.body.classList.toggle('stand-black', tab === 'stand' && UI.standTheme === 'black');
    renderTab();
    // v13.2: 오늘 탭은 renderTab 안에서 예약된 스포트라이트 정중앙 스크롤이 위치를 잡는다(scrollTo(0,0)이 이를 취소하지 않게 생략)
    if (tab !== 'schedule') window.scrollTo(0, 0);
    if (tab === 'stand') tryWakeLockIfWanted();
    updateJumpBtn();
    navSync();
  }
  function renderTab() {
    var map = { schedule: '#panel-schedule', timer: '#panel-timer', edit: '#panel-edit', nag: '#panel-nag', family: '#panel-family', stand: '#panel-stand' };
    Object.keys(map).forEach(function (k) { var el = $(map[k]); if (el) el.hidden = k !== S.tab; });
    document.body.classList.toggle('stand-black', S.tab === 'stand' && UI.standTheme === 'black');
    document.body.classList.toggle('tab-timer', S.tab === 'timer');
    if (S.tab === 'schedule') renderSchedule();
    else if (S.tab === 'timer') renderTimer();
    else if (S.tab === 'edit') renderEdit();
    else if (S.tab === 'nag') renderNag();
    else if (S.tab === 'family') renderFamily();
    else if (S.tab === 'stand') renderStand();
    renderTabbar();
  }

  /* ══════════════════════════ 일정 탭 ══════════════════════════ */
  /* ══════════════════════════ v13: 오늘 탭 (첫 화면) ══════════════════════════
     상단 헤더(날짜·시계 · 📅 캘린더 · 🖥️ 대기화면 · 원형 타임타이머)
     → 얇은 한 줄 요약 바(D-day · 달성률)
     → 프랭클린·아이젠하워 체크리스트(기본 펼침)
     → 오늘 일정 카드 스포트라이트 */
  function todaySummaryHTML() {
    var list = ddaySort(getDdays());
    var main = list.length ? list[0] : null;
    var rr = statsRange('today');
    var pct = rr.rate == null ? 0 : rr.rate;
    var ddayBtn;
    if (main) {
      var lab = ddayLabelOf(main.date);
      var cls = 'sum-chip dday' + (lab === 'D-Day' ? ' today' : (/^D\+/.test(lab) ? ' past' : ''));
      ddayBtn = '<button type="button" class="' + cls + '" id="sumDday" data-dday-open="' + esc(main.id) + '" aria-label="디데이 목록 열기 — ' + esc(main.title + ' ' + lab) + '">' +
        '<span class="sum-emoji" aria-hidden="true">' + esc(main.emoji) + '</span><span class="sum-txt">' + esc(main.title) + '</span><b class="dd-label">' + esc(lab) + '</b></button>';
    } else {
      ddayBtn = '<button type="button" class="sum-chip dday add" id="sumDday" data-dday-open="" aria-label="디데이 목록 열기 — 추가하기"><span class="sum-emoji" aria-hidden="true">📅</span><span class="sum-txt">디데이 추가</span></button>';
    }
    return '<div class="today-summary" id="todaySummary" role="region" aria-label="오늘 요약">' + ddayBtn +
      '<button type="button" class="sum-chip achv" id="sumAchv" aria-label="공부 통계 열기 — 오늘 달성률 ' + pct + '%">🎯 달성률 <b id="todayAchvPct">' + pct + '%</b></button></div>';
  }
  function updateSummaryLive() {
    var el = $('#todayAchvPct'); if (!el) return;
    var rr = statsRange('today');
    var pct = rr.rate == null ? 0 : rr.rate;
    if (el.textContent !== pct + '%') el.textContent = pct + '%';
  }
  function renderSchedule() {
    var panel = $('#panel-schedule'); if (!panel) return;
    var sched = getSched(S.mode);
    var log = getLog(S.mode);
    panel.innerHTML =
      '<div class="today-wrap' + (acPaused() ? ' ac-paused' : '') + '">' +
        pauseBannerHTML() +
        todaySummaryHTML() +
        todoCardHTML() +
        '<div id="schedBody" class="cards-body' + (sched.length ? ' pad-end' : '') + (acPaused() ? ' ac-readonly' : '') + '">' + cardsHTML(sched, log) + '</div>' +
      '</div>';
    bindToday();
    afterScheduleRender();
  }
  function rerenderSched() { if (S.tab === 'edit') renderEdit(); else renderSchedule(); }

  /* ---------- v8: 중앙 스포트라이트동 스크롤 ---------- */
  var pendingCenter = '';
  var lastSpotKey = null;
  function spotKeyOf(sched, nm) {
    var ids = [];
    for (var i = 0; i < sched.length; i++) if (coversNow(sched[i], nm)) ids.push(sched[i].id);
    if (!ids.length) {
      var info = currentInfo(sched, nm);
      if (info.block && info.index != null && (info.state === 'gap' || info.state === 'before')) ids.push('next:' + sched[info.index].id);
    }
    return S.mode + '|' + ids.join(',');
  }
  /* v13.2: 고정 헤더 아래~하단 5탭 바 위 사이 ‘실제 보이는 영역’의 세로 정중앙 */
  function visibleMidY() {
    var head = $('#appHeader'), tabbar = $('#tabbar');
    var hb = head ? head.getBoundingClientRect().bottom : 0;
    var tt = tabbar ? tabbar.getBoundingClientRect().top : 0;
    if (tt > hb) return (hb + tt) / 2;
    var hh = head ? head.getBoundingClientRect().height : 0;
    var th = tabbar ? tabbar.getBoundingClientRect().height : 64;
    return hh + Math.max(0, window.innerHeight - th - hh) / 2;
  }
  function centerSpotlight(behavior) {
    if (S.tab !== 'schedule' || S.view !== 'cards') return -1;
    var card = document.querySelector('#schedBody .block-card.is-spotlight');
    if (!card) return -1;
    var r = card.getBoundingClientRect();
    var midY = visibleMidY();
    var targetY = window.scrollY + r.top + r.height / 2 - midY;
    var viewH = document.documentElement.clientHeight || window.innerHeight;
    var maxY = Math.max(0, document.documentElement.scrollHeight - viewH);
    targetY = Math.max(0, Math.min(maxY, targetY));
    window.scrollTo({ top: Math.round(targetY), behavior: behavior || 'auto' });
    return Math.round(targetY);
  }
  function updateJumpBtn() {
    var btn = $('#nowJump'); if (!btn) return;
    if (S.tab !== 'schedule' || S.view !== 'cards') { btn.classList.remove('show'); return; }
    var card = document.querySelector('#schedBody .block-card.is-spotlight');
    if (!card) { btn.classList.remove('show'); return; }
    var r = card.getBoundingClientRect();
    var dist = Math.abs((r.top + r.height / 2) - visibleMidY());
    btn.classList.toggle('show', dist > Math.max(110, window.innerHeight * 0.16));
  }
  /* v12: 실제 폰 WebView 에서도 첫 프레임에 반드시 스포트라이트가 중앙으로 오도록
     rAF + 짧은 지연 + 폰트 준비 + load 시점까지 여러 번 맞춘다.
     사용자가 직접 스크롤·터치하면(centerSeq 증가) 남은 예약은 취소된다. */
  var centerSeq = 0, centerTargetY = -1, centerSmoothUntil = 0;
  function scheduleCenter(behavior) {
    var seq = ++centerSeq;
    var lastH = -1;
    var run = function (force) {
      if (seq !== centerSeq) return;
      if (S.tab !== 'schedule' || S.view !== 'cards') return;
      var h = document.documentElement.scrollHeight;
      // ResizeObserver 재보정은 문서 높이가 실제로 바뀐 경우에만(사용자가 스크롤한 것은 건드리지 않는다)
      if (!force && h === lastH) return;
      // 보정을 한 번이라도 했으면: 그 뒤 다른 코드/사용자가 다른 위치로 스크롤했으면 남은 예약 보정은 양보한다
      if (lastH !== -1 && Date.now() >= centerSmoothUntil && centerTargetY >= 0 && Math.abs(window.scrollY - centerTargetY) > 2) { centerSeq += 1; return; }
      var ty = centerSpotlight(behavior || 'auto');
      centerTargetY = (ty >= 0) ? ty : window.scrollY;
      centerSmoothUntil = (behavior === 'smooth') ? Date.now() + 900 : 0;
      lastH = document.documentElement.scrollHeight;
      updateJumpBtn();
    };
    var go = function () { run(true); };
    requestAnimationFrame(go);
    [90, 250].forEach(function (ms) { setTimeout(go, ms); });
    try {
      if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
        document.fonts.ready.then(function () { setTimeout(go, 40); });
      }
    } catch (e) {}
    var onLoad = function () { setTimeout(go, 90); };
    if (document.readyState === 'complete') onLoad(); else window.addEventListener('load', onLoad, { once: true });
    // v13.2: 폰트·카드 높이 등 레이아웃이 늦게 바뀌어도(Safari/WebView) 정중앙을 다시 맞춘다 — 사용자가 직접 만질 때까지만
    try {
      if (typeof ResizeObserver === 'function') {
        var ro = new ResizeObserver(function () {
          if (seq !== centerSeq) { ro.disconnect(); return; }
          run(false);
        });
        var sb = $('#schedBody'); if (sb) ro.observe(sb);
        setTimeout(function () { ro.disconnect(); }, 1500);
      }
    } catch (e) {}
  }
  // 사용자가(또는 다른 코드가) 우리 보정 위치에서 벗어나 스크롤하면 남은 예약 보정은 취소한다
  window.addEventListener('scroll', function () {
    if (!centerSeq) return;
    if (Date.now() < centerSmoothUntil) return;
    if (centerTargetY >= 0 && Math.abs(window.scrollY - centerTargetY) <= 2) return;
    centerSeq += 1;
  }, { passive: true });
  ['wheel', 'touchstart', 'pointerdown'].forEach(function (ev) {
    window.addEventListener(ev, function () { if (centerSeq) centerSeq += 1; }, { passive: true, capture: true });
  });
  function afterScheduleRender() {
    if (S.view !== 'cards') { lastSpotKey = null; updateJumpBtn(); return; }
    var sched = getSched(S.mode);
    var key = spotKeyOf(sched, nowMins());
    var pref = pendingCenter; pendingCenter = '';
    var prevY = window.scrollY;
    if (pref) {
      lastSpotKey = key;
      scheduleCenter(pref);
    } else if (key !== lastSpotKey) {
      lastSpotKey = key;
      scheduleCenter('smooth');
    } else {
      // 같은 현재 블록이면 보던 스크롤 위치를 유지한다(편집·체크 직후 방해 금지)
      requestAnimationFrame(function () { window.scrollTo(0, prevY); updateJumpBtn(); });
    }
  }

  function cardsHTML(sched, log) {
    if (!sched.length) return '<div class="empty card"><div class="empty-emoji">🧩</div><b>아직 블록이 없어요</b><p>편집 탭에서 ‘추천 일과’를 불러오거나 ‘＋ 블록 추가’로 시작해 보세요.</p><button type="button" class="btn btn-soft btn-sm" id="emptyEditBtn" data-goto-edit="1">🛠 편집 탭으로 가기</button></div>';
    var nm = nowMins();
    var info = currentInfo(sched, nm);
    var activeIds = {}, firstActive = -1;
    for (var a = 0; a < sched.length; a++) {
      if (coversNow(sched[a], nm)) { activeIds[sched[a].id] = 1; if (firstActive < 0) firstActive = a; }
    }
    var focusIdx = firstActive, upcoming = false;
    if (focusIdx < 0 && info.block && info.index != null && (info.state === 'gap' || info.state === 'before')) { focusIdx = info.index; upcoming = true; }
    var html = '', runEnd = 0;
    for (var i = 0; i < sched.length; i++) {
      var b = sched[i], tg = tagOf(b.tag), done = log[b.id], active = !!activeIds[b.id];
      var isFocus = (i === focusIdx);
      var bp = active ? blockProgress(b, nm) : null;
      var prog = active ? Math.round(bp.elapsed / Math.max(1, b.dur) * 100) : 0;
      if (i > 0) {
        // 겹쳐 진행하는 블록이 있으면 앞선 블록들 중 가장 늦게 끝나는 시각을 기준으로 빈 구간을 잰다
        var gap = b.start - runEnd;
        if (gap >= 5) html += '<div class="gap-chip"><span>☕ 여유 ' + fmtDur(gap) + ' · ' + fmtEnd(runEnd) + '–' + fmtHM(b.start) + '</span></div>';
      }
      if (blockEnd(b) > runEnd) runEnd = blockEnd(b);
      var linkObj = b.link ? linkInfo(b.link) : null;
      var cls = 'block-card' + (done ? ' done' : '') + (active ? ' now' : '') + (isFocus ? ' is-spotlight' : '') + (isFocus && !active ? ' is-upcoming' : '');
      if (firstActive >= 0 && i === firstActive - 1) cls += ' is-prev';
      if (firstActive >= 0 && i === firstActive + 1 && !active) cls += ' is-next';
      // v12: 얕은 세로 원근감 — 바로 위/아래(1단계)는 .is-adj, 그 밖(2단계+)은 .is-far
      if (!isFocus && focusIdx >= 0) {
        var distF = Math.abs(i - focusIdx);
        if (distF === 1) cls += ' is-adj';
        else if (distF >= 2) cls += ' is-far';
      }
      var spotMeta = '';
      if (isFocus && active) {
        spotMeta = '<div class="spot-meta"><b class="spot-remain">' + fmtDur(Math.max(1, Math.ceil(bp.remaining))) + ' 남음</b><span class="spot-pct">' + prog + '% 진행</span></div>';
      } else if (isFocus && upcoming) {
        spotMeta = '<div class="spot-meta"><b>' + (info.until != null ? fmtDur(info.until) + ' 뒤 시작' : '다음 일정') + '</b><span class="spot-pct">' + fmtHM(b.start) + ' 시작</span></div>';
      }
      html += '<article class="' + cls + '" data-id="' + esc(b.id) + '" style="--tc:' + tg.color + '">' +
        '<button class="check-btn" data-act="check" aria-label="' + (done ? '완료 취소' : '완료 체크') + '" aria-pressed="' + (!!done) + '">' + ICO.check + '</button>' +
        '<div class="card-main" data-act="edit" role="button" tabindex="0">' +
          '<div class="card-top"><span class="card-time">' + fmtHM(b.start) + ' – ' + fmtEnd(blockEnd(b)) + (blockEnd(b) >= 1440 ? '⁺¹' : '') + ' <em>' + fmtDur(b.dur) + '</em></span>' +
            '<span class="chip tag-chip" style="--tc:' + tg.color + '">' + tg.emoji + ' ' + esc(b.tag) + '</span>' + (b.fixed ? '<span class="fixed-pill" title="고정 일정 — 자동 채우기에서 그대로 둬요">🔒 고정</span>' : '') + (active ? '<span class="now-pill">지금</span>' : (isFocus && upcoming ? '<span class="now-pill">다음</span>' : '')) + '</div>' +
          '<h3 class="card-title">' + esc(b.title) + '</h3>' +
          (b.memo ? '<p class="card-memo">' + esc(b.memo) + '</p>' : '') +
          '<div class="card-foot">' +
            (linkObj ? '<button class="link-btn" data-act="link">' + uiIco('play', 'link-ico') + '<span>' + esc(linkObj.name) + '</span></button>' : '') +
            (done ? '<button class="rate-chip" data-act="rate" aria-label="별점 바꾸기">' + (done.stars ? '<span class="st">' + starsTxt(done.stars) + '</span> ' + STICKERS[done.stars - 1] : '⭐ 별점 남기기 ›') + '</button>'
                  : '') +
          '</div>' +
          spotMeta +
        '</div>' +
        '<button type="button" class="drag-handle card-move-grip" data-act="drag" aria-label="순서 이동"><i class="grip-bar" aria-hidden="true"></i></button>' +
        (active ? '<span class="card-prog" aria-hidden="true"><i style="width:' + prog + '%"></i></span>' : '') +
      '</article>';
    }
    return html;
  }

  function linkInfo(url) {
    for (var i = 0; i < LINK_LIST.length; i++) if (LINK_LIST[i].url === url) return LINK_LIST[i];
    var host = '';
    try { host = new URL(url).hostname.replace('www.', ''); } catch (e) {}
    return { name: host || '학습 링크', emoji: '🔗', url: url };
  }

  /* ---------- 시간표 막대 보기 ---------- */
  var BAR_PX = 1.5, BAR_MINH = 92;
  function computeRange(sched) {
    var minStart = 1440, maxStart = 0;
    sched.forEach(function (b) {
      if (b.start < minStart) minStart = b.start;
      if (b.start > maxStart) maxStart = b.start;
    });
    if (minStart < 360) return { start: 0, end: 1440 };
    if (maxStart > 1320) return { start: 360, end: 1440 };
    return { start: 360, end: 1320 };
  }
  // 앞 블록(들)과 겹치는 뒤 블록을 겹친 만큼 뒤로 밀어 올린다(연쇄) — ‘뒤 일정 밀기’ 공용
  function pushForwardFrom(out, from) {
    var maxEnd = 0, big = 0;
    for (var k = 0; k < from; k++) if (blockEnd(out[k]) > maxEnd) maxEnd = blockEnd(out[k]);
    for (var j = from; j < out.length; j++) {
      if (out[j].start < maxEnd) {
        var ov = maxEnd - out[j].start;
        out[j].start = clamp(out[j].start + ov, 0, 1439);
        if (ov > big) big = ov;
      }
      if (blockEnd(out[j]) > maxEnd) maxEnd = blockEnd(out[j]);
    }
    return big;
  }
  // idx 블록과 시간이 겹치는 다른 블록들(겹친 분·시각) — HB-05·HB-06 충돌 안내용
  function overlapsAt(out, idx) {
    var b = out[idx]; if (!b) return [];
    var bs = b.start, be = blockEnd(b), list = [];
    for (var i = 0; i < out.length; i++) {
      if (i === idx) continue;
      var x = out[i];
      var s = Math.max(bs, x.start), e = Math.min(be, blockEnd(x));
      if (e > s) list.push({ id: x.id, title: x.title, min: e - s, start: x.start, end: blockEnd(x) });
    }
    return list;
  }
  function computeLayout(sched, range) {
    // 시작 시각 순(안정 정렬)으로 겹치는 블록을 한 클러스터로 묶고, 클러스터 안에서
    // 겹치지 않는 가장 낮은 레인(열)을 배정해 같은 시각·겹침 블록을 나란히(병렬) 그린다(HB-05).
    var items = sched.map(function (b, i) { return { b: b, i: i }; })
      .sort(function (x, y) { return (x.b.start - y.b.start) || (x.i - y.i); });
    var clusters = [], cur = null;
    items.forEach(function (it) {
      var b = it.b;
      var bs = Math.max(b.start, range.start), be = Math.min(blockEnd(b), range.end);
      if (be <= range.start || bs >= range.end) return;
      if (!cur || bs >= cur.end) { cur = { start: bs, end: be, items: [] }; clusters.push(cur); }
      cur.items.push({ b: b, s: bs, e: be });
      if (be > cur.end) cur.end = be;
    });
    clusters.forEach(function (c) {
      c.items.sort(function (x, y) { return (x.s - y.s) || (x.b.start - y.b.start); });
      var laneEnds = [];
      c.items.forEach(function (it) {
        var placed = false;
        for (var l = 0; l < laneEnds.length; l++) {
          if (laneEnds[l] <= it.s) { it.lane = l; laneEnds[l] = it.e; placed = true; break; }
        }
        if (!placed) { it.lane = laneEnds.length; laneEnds.push(it.e); }
      });
      c.lanes = Math.max(1, laneEnds.length);
      if (c.lanes === 1) {
        c.height = Math.max((c.end - c.start) * BAR_PX, BAR_MINH);
        c.items[0].top = 0; c.items[0].height = c.height;
      } else {
        var h = BAR_MINH;
        c.items.forEach(function (it) {
          it.top = (it.s - c.start) * BAR_PX;
          it.height = Math.max((it.e - it.s) * BAR_PX, BAR_MINH);
          if (it.top + it.height > h) h = it.top + it.height;
        });
        c.height = h;
      }
    });
    var pieces = [], blocks = {}, y = 0, t = range.start, lastLabelY = -99, labels = [];
    function addGap(t0, t1) { if (t1 > t0) { var gh = (t1 - t0) * BAR_PX; pieces.push({ t0: t0, t1: t1, y0: y, y1: y + gh }); y += gh; } }
    clusters.forEach(function (c) {
      addGap(t, c.start);
      pieces.push({ t0: c.start, t1: c.end, y0: y, y1: y + c.height });
      c.items.forEach(function (it) {
        blocks[it.b.id] = { top: y + it.top, height: it.height, s: it.s, e: it.e, lane: it.lane, lanes: c.lanes };
      });
      y += c.height; t = c.end;
    });
    addGap(t, range.end);
    function Y(time) {
      time = clamp(time, range.start, range.end);
      for (var k = 0; k < pieces.length; k++) {
        var p = pieces[k];
        if (time <= p.t1 || k === pieces.length - 1) {
          var span = p.t1 - p.t0; var f = span <= 0 ? 0 : (time - p.t0) / span;
          return p.y0 + (p.y1 - p.y0) * clamp(f, 0, 1);
        }
      }
      return y;
    }
    for (var hh = Math.ceil(range.start / 60) * 60; hh <= range.end; hh += 60) {
      var yy = Y(hh);
      if (yy - lastLabelY >= 20 || hh === range.start) { labels.push({ min: hh, y: yy }); lastLabelY = yy; }
    }
    return { total: y, blocks: blocks, Y: Y, labels: labels, pieces: pieces };
  }
  function barHTML(sched, log) {
    if (!sched.length) return '<div class="empty card"><div class="empty-emoji">🧩</div><b>아직 블록이 없어요</b><p>‘추천 일과’를 불러오면 시간표 막대가 그려져요.</p></div>';
    var range = computeRange(sched), L = computeLayout(sched, range), nm = nowMins(), done = null;
    var html = '<div class="bar-head"><span class="range-chip">' + fmtHM(range.start) + ' – ' + fmtEnd(range.end) + '</span>' +
      '<button class="ripple-chip' + (settings.ripple ? ' on' : '') + '" id="rippleToggle" aria-pressed="' + settings.ripple + '">뒤 일정 밀기 ' + (settings.ripple ? '켜짐' : '꺼짐') + '</button>' +
      '<span class="bar-hint">▲ 시작 · ⠿ 이동 · ⇕ 길이</span></div>' +
      '<div class="tl" id="tl" style="height:' + Math.round(L.total) + 'px">';
    html += '<div class="tl-hours" id="tlHours">' + L.labels.map(function (l) {
      return '<span class="tl-hour" data-min="' + l.min + '" style="top:' + Math.round(l.y) + 'px">' + fmtEnd(l.min) + '</span>';
    }).join('') + '</div>';
    sched.forEach(function (b) {
      var tg = tagOf(b.tag), pos = L.blocks[b.id]; if (!pos) return;
      var active = coversNow(b, nm);
      var prog = active ? Math.round(blockProgress(b, nm).elapsed / Math.max(1, b.dur) * 100) : 0;
      var par = (pos.lanes || 1) > 1, ln = pos.lane || 0, lns = pos.lanes || 1;
      var bcls = 'tl-block' + (par ? ' parallel' : '') + (log[b.id] ? ' done' : '') + (active ? ' now' : '') + (pos.height <= 100 ? ' short' : '') + (b.title.length >= 15 ? ' long-title' : '');
      var laneCss = par ? (';left:calc(48px + (100% - 48px) * ' + (ln / lns).toFixed(4) + ');right:calc((100% - 48px) * ' + ((lns - 1 - ln) / lns).toFixed(4) + ')' +
        ';margin-left:' + (ln > 0 ? 2 : 0) + 'px;margin-right:' + (ln < lns - 1 ? 2 : 0) + 'px') : '';
      html += '<div class="' + bcls + '" data-id="' + esc(b.id) + '" data-lane="' + ln + '" data-lanes="' + lns + '" style="top:' + Math.round(pos.top) + 'px;height:' + Math.round(pos.height) + 'px;--tc:' + tg.color + (active ? ';--prog:' + prog + '%' : '') + laneCss + '">' +
        '<button type="button" class="tl-top-handle" aria-label="시작 시간 당기기 손잡이 — 위아래로 끌어요"><span>▲ 시작</span>' + (active ? '<em class="tl-now-tag">지금 ' + prog + '%</em>' : '') + '</button>' +
        '<div class="tl-info" data-act="edit" role="button" tabindex="0">' +
          '<span class="tl-title">' + (log[b.id] ? '✓ ' : '') + esc(b.title) + '</span>' +
          '<span class="tl-line2">' + blockLine2(b) + '</span>' +
        '</div>' +
        '<div class="tl-foot">' +
          '<button type="button" class="len-handle" data-act="len" aria-label="블록 길이 조절 — 위아래로 끌어요"><span>⇕ 길이</span></button>' +
          '<button type="button" class="tl-move-handle" aria-label="블록 위치 이동 손잡이 — 위아래로 끌어요"><span>⠿</span></button>' +
        '</div>' +
      '</div>';
    });
    if (nm >= range.start && nm <= range.end) {
      html += '<div class="now-line" id="nowLine" title="현재 시각 ' + fmtHM(nm) + '" style="top:' + Math.round(L.Y(nm)) + 'px"><span>' + fmtHM(nm) + '</span></div>';
    } else {
      html += '<div class="now-line" id="nowLine" hidden style="top:0"><span>' + fmtHM(nm) + '</span></div>';
    }
    html += '</div>';
    return html;
  }
  function blockLine2(b) {
    var tg = tagOf(b.tag), e = blockEnd(b);
    return '<i class="tl-tag">' + tg.emoji + ' ' + esc(b.tag) + '</i> · ' + fmtHM(b.start) + '–' + fmtEnd(e) + (e > 1440 ? '⁺¹' : '') + ' · ' + fmtDur(b.dur) + (b.fixed ? ' · 🔒' : '');
  }
  function initBarScroll() {
    var line = $('#nowLine');
    var top = 0;
    if (line && !line.hidden) { top = parseFloat(line.style.top) - 200; }
    else {
      var first = $('#tl .tl-block');
      if (first) { var r = first.getBoundingClientRect(); top = r.top + window.scrollY - 200; }
    }
    window.scrollTo(0, Math.max(0, top));
  }

  /* ---------- v8: 고정 헤더 시계·미니 타이머 · 스포트라이트 실시간 갱신 ---------- */
  var TOP_RING_C = 2 * Math.PI * 15;
  function clock12Parts(d) {
    var h = d.getHours(), ap = h < 12 ? '오전' : '오후', hh = h % 12;
    if (hh === 0) hh = 12;
    return { ap: ap, hm: hh + ':' + pad(d.getMinutes()) };
  }
  function nowClockText(d) {
    if (UI.timeFmt === '12') { var p = clock12Parts(d); return p.ap + ' ' + p.hm; }
    return pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function updateTopClock(d) {
    d = d || new Date();
    var el = $('#nowClock'); if (!el) return;
    el.textContent = nowClockText(d);
    el.classList.toggle('fmt12', UI.timeFmt === '12');
  }
  function topTimerState() {
    var sched = getSched(S.mode);
    if (!sched.length) return { cls: 'ready', label: '세트 비어 있음', time: '--:--', frac: 0, color: '#6C7B8A', badge: false };
    var v = timerView();
    if (!v || !v.block) return { cls: 'ready', label: '대기', time: '--:--', frac: 0, color: '#6C7B8A', badge: false };
    var tg = tagOf(v.block.tag);
    var col = tg ? tg.color : '#EE6A3A';
    var badge = v.mode === 'manual';
    var f = clamp(v.remain / Math.max(1, v.total), 0, 1);
    if (v.running) return { cls: 'running', label: '진행 중', time: fmtLeft(v.remain), frac: f, color: col, badge: badge };
    if (v.ended) return { cls: 'ended', label: '종료', time: '00:00', frac: 0, color: col, badge: badge };
    if (v.paused) return { cls: 'paused', label: '일시정지', time: fmtLeft(v.remain), frac: f, color: col, badge: badge };
    return { cls: 'ready', label: '대기', time: fmtLeft(v.remain), frac: 1, color: col, badge: badge };
  }
  function updateTopTimer() {
    var btn = $('#topTimerBtn'); if (!btn) return;
    var st = topTimerState();
    btn.classList.toggle('running', st.cls === 'running');
    btn.classList.toggle('paused', st.cls === 'paused');
    btn.style.setProperty('--tc', st.color);
    var tt = $('#topTimerTime'); if (tt) tt.textContent = st.time;
    var tl = $('#topTimerLabel'); if (tl) tl.textContent = st.label;
    var bd = $('#topTimerBadge'); if (bd) bd.hidden = !st.badge;
    var ring = $('#topTimerRing');
    if (ring) { ring.setAttribute('stroke-dasharray', TOP_RING_C.toFixed(1)); ring.setAttribute('stroke-dashoffset', (TOP_RING_C * (1 - clamp(st.frac, 0, 1))).toFixed(1)); }
    btn.setAttribute('aria-label', '타이머 크게 보기 — ' + (st.badge ? '보정 타이머 ' : '') + st.label + ' ' + st.time);
  }
  function updateSpotlightLive() {
    var el = document.querySelector('#schedBody .block-card.is-spotlight.now'); if (!el) return;
    var sched = getSched(S.mode), b = null;
    for (var i = 0; i < sched.length; i++) if (sched[i].id === el.dataset.id) b = sched[i];
    if (!b) return;
    var nm = nowMins(); if (!coversNow(b, nm)) return;
    var p = blockProgress(b, nm), pct = Math.round(p.elapsed / Math.max(1, b.dur) * 100);
    var fill = el.querySelector('.card-prog i'); if (fill) fill.style.width = pct + '%';
    var rt = el.querySelector('.spot-remain'); if (rt) rt.textContent = fmtDur(Math.max(1, Math.ceil(p.remaining))) + ' 남음';
    var sp = el.querySelector('.spot-pct'); if (sp) sp.textContent = pct + '% 진행';
  }

  /* ---------- 오늘 탭 이벤트 연결 (v13) ---------- */
  function bindToday() {
    var sd = $('#sumDday'); if (sd) sd.addEventListener('click', function () { openDdaySheet(''); });
    var sa = $('#sumAchv'); if (sa) sa.addEventListener('click', function () { openStatsSheet(); });
    var acr = $('#acResumeBtn'); if (acr) acr.addEventListener('click', function () { resumeAlarmControl(); });
    bindTodoEvents();
    bindCardBody($('#schedBody'));
    var eb = $('#emptyEditBtn'); if (eb) eb.addEventListener('click', function () { switchTab('edit'); });
  }
  function bindCardBody(body) {
    if (!body) return;
    body.addEventListener('click', function (e) {
      if (acPaused()) return;
      var actEl = e.target.closest('[data-act]'); if (!actEl) return;
      var card = actEl.closest('.block-card'); if (!card) return;
      var id = card.dataset.id;
      var act = actEl.dataset.act;
      if (act === 'check') { e.stopPropagation(); onCheckTap(id); }
      else if (act === 'link') { e.stopPropagation(); openLinkModal(id); }
      else if (act === 'rate') { e.stopPropagation(); var b = findBlock(id); if (b) openRatingSheet(b, false); }
      else if (act === 'edit') { openEditSheet({ mode: S.mode, blockId: id, ctx: 'kid' }); }
    });
    body.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var actEl = e.target.closest('[data-act="edit"]'); if (!actEl) return;
      e.preventDefault();
      var card = actEl.closest('.block-card'); if (card) openEditSheet({ mode: S.mode, blockId: card.dataset.id, ctx: 'kid' });
    });
    body.addEventListener('pointerdown', function (e) {
      if (acPaused()) return;
      var h = e.target.closest('.drag-handle');
      if (h) { var card = h.closest('.block-card'); if (card) startCardDrag(e, card, h); }
    });
  }

  /* ══════════════════════════ v13: 편집 탭 (세팅 · 관리 전용) ══════════════════════════ */
  function editSetBarHTML() {
    var rr = ruleForDate(new Date());
    var chip = ruleChipInfo(rr);
    var chips = SETS.map(function (s) {
      var on = s.id === S.mode;
      return '<button type="button" class="mode-btn' + (on ? ' active' : '') + '" data-mode="' + esc(s.id) + '" role="tab" aria-selected="' + on + '"><span class="me">' + esc(s.emoji) + '</span>' + esc(s.name) + '</button>';
    }).join('');
    return '<div class="edit-setbar">' +
      '<div class="sched-head"><span class="sched-brand"><b>지금 세트</b><small>오늘 화면에 보이는 일과</small></span>' +
      '<button type="button" class="rule-chip ' + chip.cls + '" id="ruleChip" title="' + esc(chip.title) + '" aria-label="' + esc(chip.title) + '">' + esc(chip.text) + '</button></div>' +
      '<div class="set-scroll"><div class="mode-row" id="modeRow" role="tablist" aria-label="일과 세트">' + chips +
      '<button type="button" class="set-gear" id="setManageBtn">⚙️ 세트 관리</button></div></div></div>';
  }
  function editMenuHTML(sched) {
    var undoN = undoCount();
    var goals = getGoals();
    var ddays = getDdays();
    var tiles = [
      { act: 'bar', ico: '📊', title: '시간표 막대 편집', desc: '블록 시작·길이를 끌어서 조정', wide: true },
      { act: 'sets', ico: '🗂️', title: '세트 관리 · 요일/날짜', desc: '세트 추가·복제 · 요일별 · 날짜 예약' },
      { act: 'goals', ico: '🎯', title: '목표 계산기 · 자동 채우기', desc: '목표 ' + goals.length + '개 · 고정 일정은 지키고 빈 시간 채우기' },
      { act: 'ddays', ico: '📅', title: '디데이 추가 · 관리', desc: '지금 ' + ddays.length + '개 · 대표 고정' },
      { act: 'cats', ico: '🏷️', title: '과목·활동 추가 · 관리', desc: '이름·색·이모지·통계 포함' },
      { act: 'stats', ico: '📈', title: '공부 통계', desc: '오늘 · 1주일 · 한 달 · 1년' },
      { act: 'preset', ico: '🔥', title: '추천 일과', desc: '올인원 · 표준 집중 · 여유형' },
      { act: 'add', ico: '＋', title: '블록 추가', desc: '새 일정 블록 만들기' },
      { act: 'tighten', ico: '🪄', title: '빈틈 없이 당기기', desc: '사이 빈 시간을 차례로 붙이기' },
      { act: 'undo', ico: '↩️', title: '되돌리기', desc: undoN ? (undoN + '단계 되돌릴 수 있어요') : '되돌릴 내용이 없어요', disabled: !undoN },
      { act: 'backup', ico: '📦', title: '백업 내보내기 · 불러오기', desc: '일정·체크리스트·기록을 코드·파일로 보관' },
      { act: 'night', ico: '🌙', title: '밤 1분 정리', desc: '안 끝난 오늘·A 할 일 내일로 + 한 줄 회고' },
      { act: 'menu', ico: '⋯', title: '정리 메뉴', desc: '시작 시간 일괄 이동 · 초기화' }
    ];
    var html = '<div class="edit-grid" id="editGrid">';
    tiles.forEach(function (t) {
      html += '<button type="button" class="edit-tile' + (t.wide ? ' wide' : '') + '" data-edit-act="' + t.act + '"' + (t.disabled ? ' disabled' : '') + '>' +
        '<span class="et-ico" aria-hidden="true">' + t.ico + '</span>' +
        (t.wide ? '<span class="et-txt"><b>' + esc(t.title) + '</b><small>' + esc(t.desc) + '</small></span><em>›</em>'
                : '<b>' + esc(t.title) + '</b><small>' + esc(t.desc) + '</small>') +
        '</button>';
    });
    html += '</div>';
    return html;
  }
  function editBarHTML(sched, log) {
    return '<div class="edit-bar-tools">' +
      '<button type="button" class="btn btn-soft btn-sm" id="addBtn">＋ 블록 추가</button>' +
      '<button type="button" class="btn btn-ghost btn-sm undo-btn" id="undoBtn" disabled>↩️ 되돌리기<span class="undo-count" hidden></span></button>' +
      '<button type="button" class="btn btn-soft btn-sm" id="presetBtn">🔥 추천 일과</button>' +
      '<button type="button" class="btn btn-ghost btn-sm" id="tightenBtn">🪄 빈틈 없이 당기기</button>' +
      '<button type="button" class="btn btn-ghost btn-sm" id="menuBtn">⋯ 정리</button>' +
      '</div>' +
      '<div id="editBarBody" class="bar-body">' + barHTML(sched, log) + '</div>';
  }
  function renderEdit() {
    var panel = $('#panel-edit'); if (!panel) return;
    var sched = getSched(S.mode), log = getLog(S.mode);
    var seg = S.editSeg === 'bar' ? 'bar' : 'menu';
    var unlocked = guardianUnlocked();
    panel.innerHTML = '<div class="edit-wrap">' +
      '<div class="edit-head"><div class="edit-title"><b>🛠 편집</b><small>가끔 만지는 세팅 · 관리 전용</small></div>' +
        '<button type="button" class="lock-chip' + (unlocked ? ' open' : '') + '" id="editLockChip">' + (unlocked ? '🔓 보호자 모드' : '🔒 보호자 잠금') + '</button></div>' +
      '<div class="edit-seg" id="editSeg" role="tablist" aria-label="편집 화면">' +
        '<button type="button" role="tab" data-eseg="bar" class="' + (seg === 'bar' ? 'active' : '') + '" aria-selected="' + (seg === 'bar') + '">📊 시간표 막대</button>' +
        '<button type="button" role="tab" data-eseg="menu" class="' + (seg === 'menu' ? 'active' : '') + '" aria-selected="' + (seg === 'menu') + '">🧰 세팅 메뉴</button>' +
      '</div>' +
      editSetBarHTML() +
      (seg === 'bar' ? editBarHTML(sched, log) : editMenuHTML(sched)) +
    '</div>';
    bindEdit();
    updateUndoBtn();
  }
  function bindEdit() {
    var panel = $('#panel-edit'); if (!panel) return;
    $$('#editSeg [data-eseg]', panel).forEach(function (b) {
      b.addEventListener('click', function () {
        var seg = b.dataset.eseg === 'bar' ? 'bar' : 'menu';
        if (S.editSeg === seg) return;
        S.editSeg = seg; sset('hb:editSeg', seg);
        renderEdit();
        navSync();
      });
    });
    var lk = $('#editLockChip', panel);
    if (lk) lk.addEventListener('click', function () {
      if (guardianUnlocked()) { sset('hb:unlockedUntil', 0); toast('보호자 잠금을 다시 걸었어요', null, null, 1800); renderEdit(); }
      else openGate('편집 설정은 보호자 확인이 필요해요', function () { renderEdit(); });
    });
    bindSetBar();
    if (S.editSeg === 'bar') bindBarTools();
    else bindEditMenu();
  }
  function bindBarTools() {
    var ab = $('#addBtn'); if (ab) ab.addEventListener('click', function () { openEditSheet({ mode: S.mode, blockId: null, ctx: 'kid' }); });
    var ub = $('#undoBtn'); if (ub) ub.addEventListener('click', function () { if (!ub.disabled) doUndo(); });
    var pb = $('#presetBtn'); if (pb) pb.addEventListener('click', function () { openPresetSheet('kid'); });
    var tb = $('#tightenBtn'); if (tb) tb.addEventListener('click', function () { packBlocksTight(S.mode); });
    var mb = $('#menuBtn'); if (mb) mb.addEventListener('click', openMenuSheet);
    var rt = $('#rippleToggle');
    if (rt) rt.addEventListener('click', function () {
      settings.ripple = !settings.ripple; saveSettings();
      rt.classList.toggle('on', settings.ripple);
      rt.textContent = '뒤 일정 밀기 ' + (settings.ripple ? '켜짐' : '꺼짐');
      rt.setAttribute('aria-pressed', settings.ripple);
    });
    var body = $('#editBarBody'); if (!body) return;
    body.addEventListener('click', function (e) {
      var actEl = e.target.closest('[data-act]'); if (!actEl) return;
      var card = actEl.closest('.tl-block'); if (!card) return;
      if (actEl.dataset.act === 'edit') openEditSheet({ mode: S.mode, blockId: card.dataset.id, ctx: 'kid' });
    });
    body.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var actEl = e.target.closest('[data-act="edit"]'); if (!actEl) return;
      e.preventDefault();
      var card = actEl.closest('.tl-block'); if (card) openEditSheet({ mode: S.mode, blockId: card.dataset.id, ctx: 'kid' });
    });
    body.addEventListener('pointerdown', function (e) {
      var th = e.target.closest('.tl-top-handle');
      if (th) { var ttb = th.closest('.tl-block'); if (ttb) startTopResizeDrag(e, ttb, th); return; }
      var mh = e.target.closest('.tl-move-handle');
      if (mh) { var mtb = mh.closest('.tl-block'); if (mtb) startBarMoveDrag(e, mtb, mh); return; }
      var lh = e.target.closest('.len-handle');
      if (lh) { var tb = lh.closest('.tl-block'); if (tb) startLenDrag(e, tb, lh); return; }
    });
  }
  function bindEditMenu() {
    $$('#editGrid [data-edit-act]').forEach(function (b) {
      b.addEventListener('click', function () {
        var act = b.dataset.editAct;
        if (act === 'bar') { S.editSeg = 'bar'; sset('hb:editSeg', 'bar'); renderEdit(); navSync(); }
        else if (act === 'sets') openSetsSheet('sets');
        else if (act === 'goals') openGoalsSheet();
        else if (act === 'ddays') openDdaySheet('');
        else if (act === 'cats') openCatsSheet();
        else if (act === 'stats') openStatsSheet();
        else if (act === 'preset') openPresetSheet('kid');
        else if (act === 'add') openEditSheet({ mode: S.mode, blockId: null, ctx: 'kid' });
        else if (act === 'tighten') packBlocksTight(S.mode);
        else if (act === 'undo') doUndo();
        else if (act === 'backup') openBackupSheet();
        else if (act === 'night') openNightReview();
        else if (act === 'menu') openMenuSheet();
      });
    });
  }
  function findBlock(id, mode) {
    var arr = getSched(mode || S.mode);
    for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i];
    return null;
  }

  function onCheckTap(id, fromTimer) {
    if (acPaused()) { toast('쉬는 날 · 스케줄 일시중지 중이에요', '다시 켜기', resumeAlarmControl, 2800); return; }
    var sched = getSched(S.mode), log = getLog(S.mode);
    var b = null; for (var i = 0; i < sched.length; i++) if (sched[i].id === id) b = sched[i];
    if (!b) return;
    if (log[id]) {
      if (fromTimer) { openRatingSheet(b, true); return; }
      var prevLog = log[id];
      delete log[id];
      if (!saveLog(S.mode, null, log)) { log[id] = prevLog; notifySaveFail('완료 취소를 저장하지'); return; }
      statsRecordUncheck(id, S.mode);
      toast('완료를 취소했어요', null, null, 2400);
      renderSchedule();
      return;
    }
    log[id] = { stars: 0, at: Date.now() };
    if (!saveLog(S.mode, null, log)) { delete log[id]; notifySaveFail('완료 기록을 저장하지'); return; }
    statsRecordComplete(b, S.mode);
    if (fromTimer) updateStandUI(); else renderSchedule();
    openRatingSheet(b, !!fromTimer);
  }

  /* ---------- 카드 순서 드래그 ---------- */
  function reflowOrder(orig, newOrder) {
    var gaps = [];
    for (var k = 0; k < orig.length - 1; k++) gaps.push(Math.max(0, orig[k + 1].start - blockEnd(orig[k])));
    var cur = orig.length ? orig[0].start : 0;
    return newOrder.map(function (b, k) {
      var st = clamp(Math.round(cur), 0, 1439);
      var nb = Object.assign({}, b, { start: st });
      cur = st + nb.dur + (k < gaps.length ? gaps[k] : 0);
      return nb;
    });
  }
  function startCardDrag(e, card, handle) {
    if (e.button !== undefined && e.button !== 0) return;
    e.preventDefault();
    var body = $('#schedBody'); if (!body) return;
    var cards = $$('.block-card', body); if (cards.length < 2) return;
    var from = cards.indexOf(card); if (from < 0) return;
    var mode = S.mode; var sched = getSched(mode);
    var rects = cards.map(function (c) { return c.getBoundingClientRect(); });
    var scroll0 = window.scrollY;
    var mids = rects.map(function (r) { return r.top + scroll0 + r.height / 2; });
    var heights = rects.map(function (r) { return r.height; });
    var startY = e.clientY, lastY = e.clientY, lastX = e.clientX, curIdx = from, raf = 0, done = false;
    var ghost = $('#dragGhost');
    try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    card.classList.add('dragging'); document.body.classList.add('dragging-active');

    function simFor(idx) {
      if (idx === from) return sched;
      var arr = sched.slice(); var mv = arr.splice(from, 1)[0]; arr.splice(idx, 0, mv);
      return reflowOrder(sched, arr);
    }
    function update() {
      var docDelta = (lastY - startY) + (window.scrollY - scroll0);
      var center = mids[from] + docDelta;
      var idx = 0;
      for (var i = 0; i < mids.length; i++) { if (i === from) continue; if (mids[i] < center) idx++; }
      curIdx = idx;
      card.style.transform = 'translateY(' + docDelta + 'px) scale(1.015)';
      // 형제 카드 밀어내기
      for (var j = 0; j < cards.length; j++) {
        if (j === from) continue;
        var shift = 0;
        if (from < idx && j > from && j <= idx) shift = -(heights[from] + 10);
        else if (from > idx && j >= idx && j < from) shift = (heights[from] + 10);
        cards[j].style.transform = shift ? 'translateY(' + shift + 'px)' : '';
      }
      var sim = simFor(idx); var mb = null;
      for (var k = 0; k < sim.length; k++) if (sim[k].id === sched[from].id) mb = sim[k];
      if (mb) {
        ghost.innerHTML = (idx === from ? '제자리 · ' : '') + '<b>' + fmtHM(mb.start) + ' – ' + fmtEnd(blockEnd(mb)) + '</b> · ' + fmtDur(mb.dur);
        placeGhost(ghost, lastX, lastY);
        ghost.classList.add('show');
      }
      // 가장자리 자동 스크롤
      if (lastY < 150) window.scrollBy(0, -12);
      else if (lastY > window.innerHeight - 130) window.scrollBy(0, 12);
      raf = requestAnimationFrame(update);
    }
    raf = requestAnimationFrame(update);

    function finish(commit) {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      ghost.classList.remove('show');
      try { handle.releasePointerCapture(e.pointerId); } catch (err) {}
      document.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerup', onUp);
      document.removeEventListener('pointercancel', onCancel);
      card.classList.remove('dragging'); document.body.classList.remove('dragging-active');
      cards.forEach(function (c) { c.style.transform = ''; });
      if (!commit || curIdx === from) { renderSchedule(); return; }
      if (!schedEquals(getSched(mode), sched)) { renderSchedule(); toast('다른 탭에서 일정이 바뀌어서 저장하지 않았어요. 다시 해 주세요', null, null, 3000); return; }
      var sim = simFor(curIdx);
      var beforeU = scheduleSnapshotForUndo(mode);
      if (!saveSched(mode, sim)) { renderSchedule(); notifySaveFail('저장하지'); return; }
      pushUndo('순서를 바꿨어요', mode, beforeU);
      renderSchedule();
      undoToast('순서를 바꿨어요 · ' + sim[curIdx].title.slice(0, 12));
    }
    function onMove(ev) {
      if (ev.pointerId !== e.pointerId) return;
      lastY = ev.clientY; lastX = ev.clientX;
    }
    function onUp(ev) { if (ev.pointerId === e.pointerId) finish(true); }
    function onCancel(ev) { if (ev.pointerId === e.pointerId) finish(false); }
    document.addEventListener('pointermove', onMove);
    document.addEventListener('pointerup', onUp);
    document.addEventListener('pointercancel', onCancel);
  }
  function scheduleSnapshotForUndo(mode) { return getSched(mode).map(function (b) { return Object.assign({}, b); }); }

  /* ---------- 시간표 막대: 길이 조절 ---------- */
  // 앞 블록의 끝이 앞당겨지면(newEnd < oldEnd) 원래 맞닿아 있던 바로 뒷 블록만
  // 시작을 newEnd로 당기고 길이를 늘려 끝 시각을 지킨다(끝 고정). i+2 이후는 건드리지 않는다.
  // 원래 빈틈이 있던 일정(gap > 0)은 사용자가 둔 빈 시간으로 보고 흡수하지 않는다.
  function absorbShrinkIntoNext(out, index, oldEnd) {
    var b = out[index], next = out[index + 1];
    if (!next) return 0;
    var newEnd = blockEnd(b);
    if (newEnd >= oldEnd) return 0;
    if (next.start - oldEnd > 0) return 0;
    if (next.start <= newEnd) return 0;
    var nextEnd = next.start + next.dur;
    var nd = nextEnd - newEnd;
    if (nd > 1440) nd = 1440;
    if (nd < 5) nd = 5;
    var moved = next.start - newEnd;
    next.start = newEnd;
    next.dur = nd;
    return moved;
  }
  /* ---------- 줄임 흡수 직후 ‘뒤 전체 당기기’ ---------- */
  // 바로 뒷 블록이 흡수해 늘어난 길이(min)를 원래 길이(origNextDur)로 되돌리고,
  // 그 뒤 모든 블록을 min만큼 앞으로(위로) 당겨 처음 수정 의도대로의 시간표로 복구한다.
  function pullAllAfterAbsorb(mode, nextId, min, origNextDur) {
    var sched = getSched(mode);
    var i = -1; for (var k = 0; k < sched.length; k++) if (sched[k].id === nextId) i = k;
    if (i < 0 || !(min > 0)) return;
    var before = scheduleSnapshotForUndo(mode);
    var b = sched[i];
    b.dur = (origNextDur != null) ? Math.max(5, origNextDur) : Math.max(5, b.dur - min);
    for (var j = i + 1; j < sched.length; j++) {
      var prevEnd = blockEnd(sched[j - 1]);
      sched[j].start = clamp(Math.max(sched[j].start - min, prevEnd), 0, 1439);
    }
    pushUndo('뒤 일정을 ' + min + '분 당겼어요', mode, before);
    if (!saveSched(mode, sched)) { undoStack.pop(); updateUndoBtn(); notifySaveFail('저장하지'); return; }
    if (mode === S.mode || S.tab === 'family') renderTab(); else updateUndoBtn();
    undoToast('뒤 일정을 ' + min + '분 당겼어요 · 바로 뒤 블록도 원래 길이로');
  }
  function makePullAction(mode, nextId, min, origNextDur) {
    if (!(min > 0) || !nextId) return null;
    return { label: '뒤 전체 당기기', fn: function () { pullAllAfterAbsorb(mode, nextId, min, origNextDur); } };
  }
  /* ---------- 블록 삭제 후 뒤 일정 자동 당기기 ---------- */
  // ripple 켜짐 + 삭제한 블록과 바로 뒷 블록이 맞닿아 있었으면(다음 블록이 뒤로 밀려 있던 상태 포함)
  // 삭제한 길이(cur.dur)만큼 뒤 일정을 전부 위로 당겨 원래 시간대로 복구한다.
  // 앞 블록 끝(없으면 00:00)보다 위로는 올리지 않아 겹침을 막고, 0 아래로는 내려가지 않는다.
  function simulateDeletePull(sched, idx, ripple) {
    var cur = sched[idx];
    var out = sched.filter(function (b, i) { return i !== idx; }).map(function (b) { return Object.assign({}, b); });
    if (!cur || !ripple) return { sched: out, pulled: 0 };
    var next = sched[idx + 1];
    if (!next) return { sched: out, pulled: 0 };
    if (next.start - blockEnd(cur) > 0) return { sched: out, pulled: 0 };  // 원래 빈틈이 있으면 당기지 않음
    var floor = idx > 0 ? blockEnd(sched[idx - 1]) : 0;
    var pull = Math.min(cur.dur, Math.max(0, next.start - Math.max(0, floor)));
    if (pull <= 0) return { sched: out, pulled: 0 };
    for (var k = idx; k < out.length; k++) out[k].start = clamp(out[k].start - pull, 0, 1439);
    return { sched: out, pulled: pull };
  }
  function simulateResize(sched, index, wantDur, ripple) {
    var out = sched.map(function (b) { return Object.assign({}, b); });
    var b = out[index], next = out[index + 1];
    var oldEnd = blockEnd(sched[index]);
    var dur = clamp(Math.round(wantDur / 5) * 5, 5, 1440);
    b.dur = dur;
    var overflow = 0, absorbed = 0;
    if (next) {
      overflow = blockEnd(b) - next.start;
      if (overflow > 0) {
        if (ripple) {
          for (var k = index + 1; k < out.length; k++) out[k].start = clamp(out[k].start + overflow, 0, 1439);
        } else {
          var maxDur = Math.max(5, Math.floor((next.start - b.start) / 5) * 5);
          b.dur = clamp(dur, 5, maxDur);
          overflow = 0;
        }
      } else if (overflow < 0 && ripple) {
        absorbed = absorbShrinkIntoNext(out, index, oldEnd);
      }
    }
    return { sched: out, dur: b.dur, overflow: overflow, absorbed: absorbed };
  }
  function startLenDrag(e, blockEl, handle) {
    if (e.button !== undefined && e.button !== 0) return;
    e.preventDefault();
    var id = blockEl.dataset.id, mode = S.mode;
    var sched0 = getSched(mode);
    var idx = -1; for (var i = 0; i < sched0.length; i++) if (sched0[i].id === id) idx = i;
    if (idx < 0) return;
    var b0 = sched0[idx];
    var range = computeRange(sched0);
    var L0 = computeLayout(sched0, range);
    var tl = $('#tl');
    var startY = e.clientY, lastY = e.clientY, lastX = e.clientX, scroll0 = window.scrollY, raf = 0, done = false;
    var ghost = $('#dragGhost');
    var cand = null;
    try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    blockEl.classList.add('resizing'); document.body.classList.add('dragging-active');

    function preview() {
      var docDelta = (lastY - startY) + (window.scrollY - scroll0);
      var deltaMin = Math.round(docDelta / BAR_PX / 5) * 5;
      var want = b0.dur + deltaMin;
      cand = simulateResize(sched0, idx, want, settings.ripple);
      paintBarPreview(tl, cand.sched, computeRange(cand.sched));
      var nb = cand.sched[idx];
      ghost.innerHTML = '<b>' + fmtHM(nb.start) + ' – ' + fmtEnd(blockEnd(nb)) + (blockEnd(nb) >= 1440 ? ' 다음 날' : '') + '</b> · ' + fmtDur(nb.dur) + (cand.overflow > 0 ? '<i class="gnote">뒤 일정 +' + cand.overflow + '분</i>' : '') + (cand.absorbed > 0 ? '<i class="gnote">뒤 일정 흡수 +' + cand.absorbed + '분</i>' : '');
      placeGhost(ghost, lastX, lastY);
      ghost.classList.add('show');
      if (lastY < 150) window.scrollBy(0, -10);
      else if (lastY > window.innerHeight - 130) window.scrollBy(0, 10);
      raf = requestAnimationFrame(preview);
    }
    raf = requestAnimationFrame(preview);

    function finish(commit) {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      ghost.classList.remove('show');
      try { handle.releasePointerCapture(e.pointerId); } catch (err) {}
      document.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerup', onUp);
      document.removeEventListener('pointercancel', onCancel);
      document.body.classList.remove('dragging-active');
      var changed = cand && cand.sched.some(function (b, k) { return b.dur !== sched0[k].dur || b.start !== sched0[k].start; });
      if (commit && changed) {
        if (!schedEquals(getSched(mode), sched0)) { rerenderSched(); toast('다른 탭에서 일정이 바뀌어서 저장하지 않았어요. 다시 해 주세요', null, null, 3000); return; }
        var beforeL = scheduleSnapshotForUndo(mode);
        if (!saveSched(mode, cand.sched)) { rerenderSched(); notifySaveFail('저장하지'); return; }
        pushUndo('길이를 바꿨어요', mode, beforeL);
        rerenderSched();
        var nb = cand.sched[idx];
        var nxtB = cand.sched[idx + 1], origNext = sched0[idx + 1];
        var pullAct = (cand.absorbed > 0 && nxtB) ? makePullAction(mode, nxtB.id, cand.absorbed, origNext ? origNext.dur : null) : null;
        undoToast('길이를 바꿨어요 · ' + nb.title.slice(0, 12) + ' ' + fmtDur(nb.dur), pullAct);
      } else {
        rerenderSched();
      }
    }
    function onMove(ev) { if (ev.pointerId === e.pointerId) { lastY = ev.clientY; lastX = ev.clientX; } }
    function onUp(ev) { if (ev.pointerId === e.pointerId) finish(true); }
    function onCancel(ev) { if (ev.pointerId === e.pointerId) finish(false); }
    document.addEventListener('pointermove', onMove);
    document.addEventListener('pointerup', onUp);
    document.addEventListener('pointercancel', onCancel);
  }

  /* ---------- 시간표 막대: 블록 이동 · 시작시간 당기기 ---------- */
  function copySched(arr) { return arr.map(function (b) { return Object.assign({}, b); }); }
  function timeAtY(L, y) {
    var ps = L.pieces || [];
    if (!ps.length) return 0;
    var last = ps[ps.length - 1];
    if (y <= 0) return ps[0].t0 + y / BAR_PX;
    if (y >= L.total) return last.t1 + (y - L.total) / BAR_PX;
    for (var k = 0; k < ps.length; k++) {
      var p = ps[k];
      if (y <= p.y1 || k === ps.length - 1) {
        var span = p.y1 - p.y0;
        var f = span <= 0 ? 1 : clamp((y - p.y0) / span, 0, 1);
        return p.t0 + (p.t1 - p.t0) * f;
      }
    }
    return last.t1;
  }
  function placeGhost(ghost, x, y) {
    var below = y < 84;
    ghost.classList.toggle('below', below);
    ghost.style.left = clamp(x, 110, window.innerWidth - 110) + 'px';
    ghost.style.top = (below ? y + 46 : y - 18) + 'px';
  }
  function paintBarPreview(tl, sched, range) {
    var L = computeLayout(sched, range);
    sched.forEach(function (b) {
      var el = tl.querySelector('.tl-block[data-id="' + (window.CSS && CSS.escape ? CSS.escape(b.id) : b.id) + '"]');
      var pos = L.blocks[b.id];
      if (el && pos) {
        el.style.top = Math.round(pos.top) + 'px';
        el.style.height = Math.round(pos.height) + 'px';
        var par = (pos.lanes || 1) > 1, ln = pos.lane || 0, lns = pos.lanes || 1;
        el.classList.toggle('parallel', par);
        el.setAttribute('data-lane', ln); el.setAttribute('data-lanes', lns);
        if (par) {
          el.style.left = 'calc(48px + (100% - 48px) * ' + (ln / lns).toFixed(4) + ')';
          el.style.right = 'calc((100% - 48px) * ' + ((lns - 1 - ln) / lns).toFixed(4) + ')';
          el.style.marginLeft = (ln > 0 ? 2 : 0) + 'px'; el.style.marginRight = (ln < lns - 1 ? 2 : 0) + 'px';
        } else {
          el.style.left = ''; el.style.right = ''; el.style.marginLeft = ''; el.style.marginRight = '';
        }
        var l2 = el.querySelector('.tl-line2');
        if (l2) l2.innerHTML = blockLine2(b);
      }
    });
    var hoursEl = $('#tlHours', tl);
    if (hoursEl) hoursEl.innerHTML = L.labels.map(function (l) {
      return '<span class="tl-hour" data-min="' + l.min + '" style="top:' + Math.round(l.y) + 'px">' + fmtEnd(l.min) + '</span>';
    }).join('');
    var nl = $('#nowLine'); var nm = nowMins();
    if (nl) {
      if (nm >= range.start && nm <= range.end) { nl.hidden = false; nl.style.top = Math.round(L.Y(nm)) + 'px'; }
      else { nl.hidden = true; }
    }
    tl.style.height = Math.round(L.total) + 'px';
    return L;
  }
  // 블록 전체 이동: 시작 시각만 5분 단위로 바꾸고(길이 유지) 시작 순으로 다시 껴넣은 뒤 겹침을 정리한다.
  //  · ripple 켜짐: 내가 놓은 자리가 우선. 그 자리에 걸린 블록들은 내 블록 뒤로 밀려나고, 뒤 블록도 겹친 만큼 함께 밀린다.
  //  · ripple 꺼짐: 빈 자리에만 놓는다. 앞 블록과 겹치면 그 블록 끝에 붙고, 다음 블록과 겹치면 다음 블록 앞에서 멈춘다(자리가 없으면 제자리).
  function simulateMove(sched, index, wantStart, ripple, maxStart) {
    var hi = (maxStart == null ? 1435 : maxStart);
    var want = clamp(Math.round(wantStart / 5) * 5, 0, hi);
    var moved = Object.assign({}, sched[index]);
    var rest = [];
    for (var i = 0; i < sched.length; i++) if (i !== index) rest.push(Object.assign({}, sched[i]));
    var before = [], after = [];
    for (var j = 0; j < rest.length; j++) { if (rest[j].start < want) before.push(rest[j]); else after.push(rest[j]); }
    var out, shifted = 0, snapped = false, blocked = false;
    if (ripple) {
      while (before.length && blockEnd(before[before.length - 1]) > want) after.unshift(before.pop());
      moved.start = want;
      out = before.concat([moved], after);
      for (var k = before.length + 1; k < out.length; k++) {
        var pe = blockEnd(out[k - 1]);
        if (out[k].start < pe) {
          var ov = pe - out[k].start;
          for (var q = k; q < out.length; q++) out[q].start = clamp(out[q].start + ov, 0, 1439);
          shifted += ov;
        }
      }
    } else {
      moved.start = want;
      var prev = before.length ? before[before.length - 1] : null;
      if (prev && blockEnd(prev) > moved.start) { moved.start = blockEnd(prev); snapped = true; }
      var next = after.length ? after[0] : null;
      if (next && blockEnd(moved) > next.start) {
        var floor = prev ? blockEnd(prev) : 0;
        var fit = Math.floor((next.start - moved.dur) / 5) * 5;
        if (fit >= floor && fit >= 0) moved.start = fit;
        else blocked = true;
      }
      out = before.concat([moved], after);
    }
    if (blocked) return { sched: copySched(sched), changed: false, blocked: true, snapped: false, shifted: 0, start: sched[index].start, dur: sched[index].dur, id: moved.id };
    var changed = out.some(function (b, k) { return b.id !== sched[k].id || b.start !== sched[k].start || b.dur !== sched[k].dur; });
    return { sched: out, changed: changed, blocked: false, snapped: snapped, shifted: shifted, start: moved.start, dur: moved.dur, id: moved.id };
  }
  // 상단 시작시간 당기기: 종료 시각은 고정하고 시작만 5분 단위로 옮긴다(최소 길이 5분).
  //  · 앞 블록과 겹치면 ripple 켜짐 → 앞 블록들을 같은 만큼 함께 위로 당김(첫 블록이 00:00 에 닿으면 한계) / 꺼짐 → 앞 블록 끝에서 멈춤.
  function simulateTopResize(sched, index, wantStart, ripple) {
    var out = copySched(sched);
    var b = out[index];
    var end = blockEnd(b);
    var want = Math.round(wantStart / 5) * 5;
    var ns = clamp(want, 0, Math.max(0, end - 5));
    var limit = '', pulled = 0;
    if (want > end - 5) limit = 'min5';
    if (want < 0) limit = 'top00';
    if (ns < b.start) {
      var prevEnd = index > 0 ? blockEnd(out[index - 1]) : 0;
      if (ns < prevEnd) {
        if (ripple) {
          var pull = prevEnd - ns;
          var maxPull = out[0].start;
          if (pull > maxPull) { pull = maxPull; ns = prevEnd - maxPull; limit = 'top00'; }
          if (pull > 0) { for (var k = 0; k < index; k++) out[k].start = out[k].start - pull; pulled = pull; }
        } else {
          ns = prevEnd; limit = 'blocked';
        }
      }
    }
    b.start = ns;
    b.dur = end - ns;
    var changed = out.some(function (x, k) { return x.start !== sched[k].start || x.dur !== sched[k].dur; });
    return { sched: out, changed: changed, limit: limit, pulled: pulled, start: ns, dur: b.dur, id: b.id };
  }
  function startBarMoveDrag(e, blockEl, handle) {
    if (e.button !== undefined && e.button !== 0) return;
    e.preventDefault();
    var id = blockEl.dataset.id, mode = S.mode;
    var sched0 = getSched(mode);
    var idx = -1; for (var i = 0; i < sched0.length; i++) if (sched0[i].id === id) idx = i;
    if (idx < 0) return;
    var b0 = sched0[idx];
    var range0 = computeRange(sched0);
    var L0 = computeLayout(sched0, range0);
    var tl = $('#tl'); if (!tl) return;
    var tlTopDoc = tl.getBoundingClientRect().top + window.scrollY;
    var startY = e.clientY, lastY = e.clientY, lastX = e.clientX, scroll0 = window.scrollY, raf = 0, done = false;
    var ghost = $('#dragGhost');
    var t0 = timeAtY(L0, startY + scroll0 - tlTopDoc);
    var cand = null;
    try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    blockEl.classList.add('moving'); document.body.classList.add('dragging-active');

    function preview() {
      var docY = lastY + window.scrollY - tlTopDoc;
      var delta = timeAtY(L0, docY) - t0;
      cand = simulateMove(sched0, idx, b0.start + delta, settings.ripple, range0.end - 5);
      var range1 = computeRange(cand.sched);
      paintBarPreview(tl, cand.sched, range1);
      var ce = cand.start + cand.dur;
      var gtxt = '<b>' + fmtHM(cand.start) + ' – ' + fmtEnd(ce) + (ce > 1440 ? ' 다음 날' : '') + '</b> · ' + fmtDur(cand.dur);
      if (cand.shifted > 0) gtxt += '<i class="gnote">뒤 일정 +' + cand.shifted + '분</i>';
      if (cand.snapped) gtxt += '<i class="gnote">앞 블록 뒤에 붙음</i>';
      if (cand.blocked) gtxt += '<i class="gnote">⛔ 자리가 좁아 멈춤</i>';
      ghost.innerHTML = gtxt;
      placeGhost(ghost, lastX, lastY);
      ghost.classList.add('show');
      if (lastY < 150) window.scrollBy(0, -10);
      else if (lastY > window.innerHeight - 130) window.scrollBy(0, 10);
      raf = requestAnimationFrame(preview);
    }
    raf = requestAnimationFrame(preview);

    function finish(commit) {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      ghost.classList.remove('show');
      try { handle.releasePointerCapture(e.pointerId); } catch (err) {}
      document.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerup', onUp);
      document.removeEventListener('pointercancel', onCancel);
      document.body.classList.remove('dragging-active');
      blockEl.classList.remove('moving');
      if (commit && cand && cand.changed) {
        var nb = null; for (var k = 0; k < cand.sched.length; k++) if (cand.sched[k].id === id) nb = cand.sched[k];
        if (!schedEquals(getSched(mode), sched0)) { rerenderSched(); toast('다른 탭에서 일정이 바뀌어서 저장하지 않았어요. 다시 해 주세요', null, null, 3000); return; }
        var beforeM = scheduleSnapshotForUndo(mode);
        if (!saveSched(mode, cand.sched)) { rerenderSched(); notifySaveFail('저장하지'); return; }
        pushUndo('블록 위치를 옮겼어요', mode, beforeM);
        rerenderSched();
        undoToast('블록을 옮겼어요 · ' + nb.title.slice(0, 12) + ' ' + fmtHM(nb.start) + '–' + fmtEnd(blockEnd(nb)));
      } else {
        rerenderSched();
      }
    }
    function onMove(ev) { if (ev.pointerId === e.pointerId) { lastY = ev.clientY; lastX = ev.clientX; } }
    function onUp(ev) { if (ev.pointerId === e.pointerId) finish(true); }
    function onCancel(ev) { if (ev.pointerId === e.pointerId) finish(false); }
    document.addEventListener('pointermove', onMove);
    document.addEventListener('pointerup', onUp);
    document.addEventListener('pointercancel', onCancel);
  }
  function startTopResizeDrag(e, blockEl, handle) {
    if (e.button !== undefined && e.button !== 0) return;
    e.preventDefault();
    var id = blockEl.dataset.id, mode = S.mode;
    var sched0 = getSched(mode);
    var idx = -1; for (var i = 0; i < sched0.length; i++) if (sched0[i].id === id) idx = i;
    if (idx < 0) return;
    var b0 = sched0[idx];
    var range0 = computeRange(sched0);
    var L0 = computeLayout(sched0, range0);
    var tl = $('#tl'); if (!tl) return;
    var tlTopDoc = tl.getBoundingClientRect().top + window.scrollY;
    var startY = e.clientY, lastY = e.clientY, lastX = e.clientX, scroll0 = window.scrollY, raf = 0, done = false;
    var ghost = $('#dragGhost');
    var t0 = timeAtY(L0, startY + scroll0 - tlTopDoc);
    var cand = null;
    try { handle.setPointerCapture(e.pointerId); } catch (err) {}
    blockEl.classList.add('resizing'); document.body.classList.add('dragging-active');

    function preview() {
      var docY = lastY + window.scrollY - tlTopDoc;
      var delta = timeAtY(L0, docY) - t0;
      cand = simulateTopResize(sched0, idx, b0.start + delta, settings.ripple);
      var range1 = computeRange(cand.sched);
      paintBarPreview(tl, cand.sched, range1);
      var ce = cand.start + cand.dur;
      var gtxt = '<b>' + fmtHM(cand.start) + ' – ' + fmtEnd(ce) + (ce > 1440 ? ' 다음 날' : '') + '</b> · ' + fmtDur(cand.dur);
      if (cand.pulled > 0) gtxt += '<i class="gnote">앞 일정 함께 -' + cand.pulled + '분</i>';
      if (cand.limit === 'top00') gtxt += '<i class="gnote">⛔ 00:00 한계</i>';
      else if (cand.limit === 'blocked') gtxt += '<i class="gnote">⛔ 앞 일정에 막혀 멈춤</i>';
      else if (cand.limit === 'min5') gtxt += '<i class="gnote">최소 5분</i>';
      ghost.innerHTML = gtxt;
      placeGhost(ghost, lastX, lastY);
      ghost.classList.add('show');
      if (lastY < 150) window.scrollBy(0, -10);
      else if (lastY > window.innerHeight - 130) window.scrollBy(0, 10);
      raf = requestAnimationFrame(preview);
    }
    raf = requestAnimationFrame(preview);

    function finish(commit) {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      ghost.classList.remove('show');
      try { handle.releasePointerCapture(e.pointerId); } catch (err) {}
      document.removeEventListener('pointermove', onMove);
      document.removeEventListener('pointerup', onUp);
      document.removeEventListener('pointercancel', onCancel);
      document.body.classList.remove('dragging-active');
      blockEl.classList.remove('resizing');
      if (commit && cand && cand.changed) {
        if (!schedEquals(getSched(mode), sched0)) { rerenderSched(); toast('다른 탭에서 일정이 바뀌어서 저장하지 않았어요. 다시 해 주세요', null, null, 3000); return; }
        var beforeT = scheduleSnapshotForUndo(mode);
        if (!saveSched(mode, cand.sched)) { rerenderSched(); notifySaveFail('저장하지'); return; }
        pushUndo('시작 시간을 바꿨어요', mode, beforeT);
        rerenderSched();
        undoToast('시작 시간을 바꿨어요 · ' + b0.title.slice(0, 12) + ' ' + fmtHM(cand.start) + '–' + fmtEnd(cand.start + cand.dur));
      } else {
        rerenderSched();
      }
    }
    function onMove(ev) { if (ev.pointerId === e.pointerId) { lastY = ev.clientY; lastX = ev.clientX; } }
    function onUp(ev) { if (ev.pointerId === e.pointerId) finish(true); }
    function onCancel(ev) { if (ev.pointerId === e.pointerId) finish(false); }
    document.addEventListener('pointermove', onMove);
    document.addEventListener('pointerup', onUp);
    document.addEventListener('pointercancel', onCancel);
  }

  /* ---------- 학습 링크 팝업 ---------- */
  function openLinkModal(id) {
    var b = findBlock(id); if (!b || !b.link) return;
    var li = linkInfo(b.link);
    pushModal({
      id: 'link',
      html: function () {
        return '<div class="sheet-grip"></div><div class="link-modal">' +
          '<div class="link-big-emoji">' + li.emoji + '</div>' +
          '<h2 class="sheet-title">' + esc(li.name) + '</h2>' +
          '<p class="sheet-sub">' + esc(b.title) + ' · ' + fmtDur(b.dur) + '</p>' +
          '<div class="link-url">' + esc(b.link) + '</div>' +
          '<a class="btn btn-primary btn-big btn-block" id="linkOpen" href="' + esc(b.link) + '" target="_blank" rel="noopener">' + uiIco('play') + '<span>학습 페이지 열기</span></a>' +
          '<button class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:8px">닫기</button>' +
          '</div>';
      },
      bind: function (root) {
        var a = $('#linkOpen', root); if (a) a.addEventListener('click', function () { setTimeout(function () { popModal(); }, 150); });
      }
    });
  }

  /* ---------- 별점 · 완료 보상 ---------- */
  function catForBlock(b) {
    if (!b) return 'math';
    var t = (b.title || '') + ' ' + (b.memo || '');
    if (/기상|아침/.test(t)) return 'wake';
    if (/등교|학교|수업/.test(t)) return 'school';
    if (/물|간식|스트레칭/.test(t)) return 'water';
    if (/숙제/.test(t)) return 'homework';
    if (/독서|책/.test(t)) return 'reading';
    if (/게임|유튜브|화면|자유놀이|가족 시간/.test(t)) return 'screenoff';
    if (/정리|청소/.test(t)) return 'tidy';
    if (/양치|씻기|취침 준비/.test(t)) return 'teeth';
    if (/취침|잠자리/.test(t)) return 'sleep';
    if (/운동|산책|나들이/.test(t)) return 'exercise';
    if (b.tag === '수학' || /수학|연산|개념|오답|사고력|심화|도형/.test(t)) return 'math';
    if (b.tag === '국어' || b.tag === '독서') return 'reading';
    if (b.tag === '운동') return 'exercise';
    if (b.tag === '영어' || b.tag === '한문' || b.tag === '다개국어') return 'homework';
    if (b.tag === '음악') return 'homework';
    return 'homework';
  }
  var STAGE_IDX = { before: 0, start: 1, late: 2, done: 3 };
  function getCustomMap() { return store.get(K.custom, {}); }
  function phraseKey(tone, cat, stage) { return tone + '|' + cat + '|' + stage; }
  /* ---------- v11: 52종 말투 팩 연결 ----------
     · 기본 4말투는 hb:settings:v1 의 tone 그대로
     · 52종 팩을 고르면 hb:nagPack 에 팩 id 가 저장되고, 말투 id 는 'pack:<id>' 가 된다
     · 말투 id 가 'pack:<id>' 면 문구는 팩의 4단계 대사(그날그날 다른 변형), 목소리는 팩의 언어·높낮이·속도 */
  function packIdOfVoice(tone) { return (typeof tone === 'string' && tone.indexOf('pack:') === 0) ? tone.slice(5) : null; }
  function selectedPackId() {
    if (!VP) return null;
    var v = store.get(K.nagPack, null);
    if (v && typeof v === 'object') v = v.id || null;
    return (v && VP.get(v)) ? String(v) : null;
  }
  function selectedPack() { var id = selectedPackId(); return id ? VP.get(id) : null; }
  function packAsTone(p) {
    return { id: 'pack:' + p.id, packId: p.id, isPack: true, name: p.name, short: p.short || p.name, emoji: p.emoji, desc: p.desc || '',
      color: p.color || '#EB6534', pitch: p.pitch, rate: p.rate, lang: p.lang || 'ko-KR', audioUrl: p.audioUrl || null,
      voiceTag: p.voiceTag || '', voiceChip: p.voiceChip || '' };
  }
  /* ---------- v13.3: 내 목소리 (직접 녹음) 사용자 전용 슬롯 ----------
     · 정의: hb:customVoices:v1 — [{ id, name, emoji, desc, createdAt }] (개수 제한 없음)
     · 선택: hb:nagCustomVoice — 기본 4말투(hb:settings:v1.tone)·52종 팩(hb:nagPack)과 완전 분리
     · 말투 id: 'custom:<id>' → 녹음 키 'custom:<id>|<상황>|<단계>' 가 기존 IDB·네이티브 voiceKey 체계를 그대로 탄다 */
  var CUSTOM_VOICE_EMOJIS = ['👩', '👨', '👵', '👴', '👧', '👦', '👩‍🦰', '🧔', '👩‍🏫', '👨‍🏫', '🧑', '👶'];
  function sanitizeCustomVoice(v) {
    if (!v || typeof v !== 'object') return null;
    var id = String(v.id || '').trim().slice(0, 40);
    var name = String(v.name == null ? '' : v.name).trim().slice(0, 16);
    if (!id || !name) return null;
    var emoji = String(v.emoji || '👩').trim().slice(0, 8) || '👩';
    var desc = String(v.desc == null ? '' : v.desc).trim().slice(0, 30);
    var createdAt = Number(v.createdAt) || Date.now();
    return { id: id, name: name, emoji: emoji, desc: desc, createdAt: createdAt };
  }
  function getCustomVoices() {
    var raw = store.get(K.customVoices, []);
    if (!Array.isArray(raw)) return [];
    var out = [], seen = {};
    raw.forEach(function (v) {
      var c = sanitizeCustomVoice(v);
      if (!c || seen[c.id]) return;
      seen[c.id] = 1; out.push(c);
    });
    return out;
  }
  function saveCustomVoices(list) { return store.set(K.customVoices, list || []); }
  function customVoiceIdOfTone(tone) { return (typeof tone === 'string' && tone.indexOf('custom:') === 0) ? tone.slice(7) : null; }
  function findCustomVoice(id) {
    if (!id) return null;
    var list = getCustomVoices();
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function selectedCustomVoiceId() {
    var v = store.get(K.customVoice, null);
    if (v && typeof v === 'object') v = v.id || null;
    v = v ? String(v) : null;
    return (v && findCustomVoice(v)) ? v : null;
  }
  function selectedCustomVoice() { var id = selectedCustomVoiceId(); return id ? findCustomVoice(id) : null; }
  function saveCustomVoicePick(id) {
    if (id) { if (!store.set(K.customVoice, String(id))) { notifySaveFail('내 목소리를 선택한 상태를 저장하지'); return false; } }
    else store.del(K.customVoice);
    famSnapSoon();
    return true;
  }
  function customAsTone(v) {
    return { id: 'custom:' + v.id, customId: v.id, isCustom: true, isPack: false, name: v.name, short: v.name, emoji: v.emoji || '👩',
      desc: v.desc || '내가 직접 녹음한 목소리', color: '#EB6534', pitch: 1.0, rate: 1.0, lang: 'ko-KR', audioUrl: null,
      voiceTag: '', voiceChip: '내 목소리' };
  }
  function activeTone() {
    var p = selectedPack(); if (p) return packAsTone(p);
    var cv = selectedCustomVoice(); if (cv) return customAsTone(cv);
    return TONE_MAP[settings.tone] || TONES[0];
  }
  function taskForCat(cat) {
    var sched = getSched(S.mode);
    if (S.nagCat === 'auto') {
      var nm = nowMins(), info = currentInfo(sched, nm);
      var b = info.block || sched[0] || null;
      if (info.state === 'active' && b && blockEnd(b) > 1440 && nm < blockEnd(b) - 1440 && info.next) b = info.next.block;
      if (b && b.title) return b.title;
    }
    for (var i = 0; i < sched.length; i++) if (catForBlock(sched[i]) === cat) return sched[i].title;
    return (CAT_MAP[cat] || { name: '공부' }).name;
  }
  function packPhrase(packId, cat, stage, taskTitle, seed) {
    if (!VP) return '';
    var p = VP.get(packId); if (!p) return '';
    var catObj = CAT_MAP[cat] || { name: '' };
    var ctx = { task: taskTitle || taskForCat(cat), catId: cat, label: catObj.name };
    return VP.line(p, STAGE_IDX[stage], ctx, seed == null ? (packId + '|' + cat + '|' + stage + '|' + dateKey()) : seed);
  }
  function defaultPhrase(tone, cat, stage) {
    var pid = packIdOfVoice(tone);
    if (pid) return packPhrase(pid, cat, stage);
    if (customVoiceIdOfTone(tone)) {
      // 내 목소리는 문구를 따로 고치지 않으면 지금 기본 말투의 문장을 그대로 빌려 쓴다
      var base = TONE_MAP[settings.tone] ? settings.tone : 'coach';
      var bp = PHRASES[base] && PHRASES[base][cat];
      return (bp && bp[STAGE_IDX[stage]]) || '';
    }
    var p = PHRASES[tone] && PHRASES[tone][cat];
    return (p && p[STAGE_IDX[stage]]) || '';
  }
  function getPhrase(tone, cat, stage, taskTitle) {
    var k = phraseKey(tone, cat, stage);
    var cm = getCustomMap();
    if (cm[k]) return cm[k];
    var pid = packIdOfVoice(tone);
    if (pid) return packPhrase(pid, cat, stage, taskTitle);
    return defaultPhrase(tone, cat, stage);
  }
  function saveNagPack(id) {
    if (id) { if (!store.set(K.nagPack, id)) { notifySaveFail('말투 팩을 저장하지'); return false; } }
    else store.del(K.nagPack);
    famSnapSoon();
    return true;
  }
  function openRatingSheet(b, fromTimer) {
    var tone = activeTone();
    var cat = catForBlock(b);
    var praise = getPhrase(tone.id, cat, 'done', b.title);
    pushModal({
      id: 'rating',
      cls: 'center rate-sheet',
      html: function () {
        return '<div class="rate-top">🎉</div>' +
          '<h2 class="sheet-title rate-title">' + esc(b.title) + ' 완료!</h2>' +
          '<p class="rate-praise">' + esc(praise) + '</p>' +
          '<p class="rate-q">스스로 어땠나요? 별을 눌러 보세요</p>' +
          '<div class="stars-row">' + [1, 2, 3].map(function (n) {
            return '<button class="star-btn" data-stars="' + n + '"><span class="star-ico">' + new Array(n + 1).join('★') + '</span><b>' + STAR_LABELS[n - 1] + '</b><small>' + STAR_SUBS[n - 1] + '</small></button>';
          }).join('') + '</div>' +
          '<button class="btn btn-ghost btn-block" id="rateSkip">별점 없이 닫기</button>';
      },
      bind: function (root) {
        $$('.star-btn', root).forEach(function (btn) {
          btn.addEventListener('click', function () {
            var n = +btn.dataset.stars;
            var log = getLog(S.mode);
            if (log[b.id]) { log[b.id].stars = n; log[b.id].sticker = STICKERS[n - 1]; log[b.id].at = log[b.id].at || Date.now(); }
            else log[b.id] = { stars: n, at: Date.now() };
            if (!saveLog(S.mode, null, log)) {
              notifySaveFail('별점을 저장하지');
              return;  // 저장 실패: 별점 시트를 닫지 않고 입력을 지킨다
            }
            popModal();
            confetti();
            speak(praise, tone.id, null, true);
            toast('⭐ ' + n + '개! ' + STICKERS[n - 1] + ' 스티커를 모았어요', null, null, 3200);
            if (fromTimer) { finishTimerAfterDone(b); }
            if (S.tab === 'schedule') renderSchedule(); else renderTab();
            if (S.tab === 'stand') renderStand();
          });
        });
        var sk = $('#rateSkip', root); if (sk) sk.addEventListener('click', function () {
          popModal();
          if (fromTimer) finishTimerAfterDone(b);
          if (S.tab === 'schedule') renderSchedule();
        });
      }
    });
  }
  function confetti() {
    var layer = $('#confettiLayer'); if (!layer) return;
    var emo = ['⭐', '🎉', '🏆', '✨', '😊', '🌟', '💛', '🎈'];
    var cx = window.innerWidth / 2, cy = window.innerHeight * 0.42;
    for (var i = 0; i < 26; i++) {
      var p = document.createElement('span');
      p.className = 'confetti-piece';
      p.textContent = emo[i % emo.length];
      var ang = Math.random() * Math.PI * 2, dist = 90 + Math.random() * 190;
      p.style.left = cx + 'px'; p.style.top = cy + 'px';
      p.style.setProperty('--dx', Math.round(Math.cos(ang) * dist) + 'px');
      p.style.setProperty('--dy', Math.round(Math.sin(ang) * dist - 60) + 'px');
      p.style.setProperty('--rot', Math.round((Math.random() - 0.5) * 520) + 'deg');
      p.style.animationDelay = Math.round(Math.random() * 120) + 'ms';
      layer.appendChild(p);
      (function (el) { setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1700); })(p);
    }
  }

  /* ---------- 일정 편집 연산 · 두 탭 충돌 방지(HB-01 · HB-05 · HB-06) ---------- */
  function findInSched(arr, id) {
    for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i];
    return null;
  }
  function sameBlock(a, b) {
    return !!(a && b) && a.id === b.id && a.start === b.start && a.dur === b.dur &&
      a.title === b.title && a.tag === b.tag && (a.link || '') === (b.link || '') && (a.memo || '') === (b.memo || '') && (!!a.fixed === !!b.fixed);
  }
  function schedEquals(a, b) {
    if (!a || !b || a.length !== b.length) return false;
    for (var i = 0; i < a.length; i++) if (!sameBlock(a[i], b[i])) return false;
    return true;
  }
  // 편집(제목·시각·길이·추가·삭제) 하나를 일정 배열에 적용한다.
  //  · 밀기 켜짐: 내가 놓은 새 자리를 우선하고, 겹치는 앞 블록은 뒤로 넘기며 뒤 블록을 연쇄로 민다(끌어 옮기기와 같은 규칙)
  //  · 밀기 꺼짐: 겹쳐도 자리는 그대로 두고 병렬로 표시한다(HB-05) — 남은 겹침은 overlaps로 알려 준다
  //  · 줄여서 바로 뒤 블록과 틈이 생기면 그 블록만 흡수(끝 고정)하고 [뒤 전체 당기기] 정보를 돌려준다
  function applyEditOp(sched, blockId, fm, ripple) {
    var rest = [], old = null, oldIdx = -1;
    for (var i = 0; i < sched.length; i++) {
      if (sched[i].id === blockId) { old = sched[i]; oldIdx = i; }
      else rest.push({ b: Object.assign({}, sched[i]), oi: i });
    }
    if (!old) return null;
    var oldEnd = blockEnd(old);
    var nextOrig = (oldIdx + 1 < sched.length) ? sched[oldIdx + 1] : null;
    var origNextDur = nextOrig ? nextOrig.dur : 0;
    var cur = Object.assign({}, old, fm);
    // 최신 일정이 정렬돼 있지 않아도 시작 시각 순으로 다시 세운다(같은 시각은 원래 순서 유지)
    rest.sort(function (x, y) { return (x.b.start - y.b.start) || (x.oi - y.oi); });
    var before = [], after = [];
    for (var r = 0; r < rest.length; r++) {
      var rb = rest[r].b;
      // 같은 시작 시각이면 원래 나보다 앞에 있던 블록 뒤, 뒤에 있던 블록 앞에 놓는다
      if (rb.start < cur.start || (rb.start === cur.start && rest[r].oi < oldIdx)) before.push(rb); else after.push(rb);
    }
    if (ripple) {
      while (before.length && blockEnd(before[before.length - 1]) > cur.start) after.unshift(before.pop());
    }
    var out = before.concat([cur], after);
    var ins = before.length;
    var absorbed = 0, pushed = 0, pullInfo = null;
    if (ripple && nextOrig && out[ins + 1] && out[ins + 1].id === nextOrig.id) {
      var newEnd = blockEnd(cur);
      if (newEnd < oldEnd && nextOrig.start <= oldEnd && nextOrig.start > newEnd) {
        var moved = nextOrig.start - newEnd;
        var target = out[ins + 1];
        target.start = newEnd;
        target.dur = Math.max(5, Math.min(1440, (nextOrig.start + nextOrig.dur) - newEnd));
        absorbed = moved;
        pullInfo = { nextId: target.id, min: moved, origNextDur: origNextDur };
      }
    }
    if (ripple) pushed = pushForwardFrom(out, ins + 1);
    return { sched: out, idx: ins, absorbed: absorbed, pushed: pushed, pullInfo: pullInfo, overlaps: overlapsAt(out, ins) };
  }
  function applyOpToSched(sched, op) {
    if (!op) return null;
    if (op.kind === 'add') {
      var out = copySched(sched);
      var nb = Object.assign({}, op.block);
      var ins = out.length;
      for (var k = 0; k < out.length; k++) {
        if (op.isCopy ? (out[k].start >= nb.start) : (out[k].start > nb.start)) { ins = k; break; }
      }
      out.splice(ins, 0, nb);
      var pushed = 0;
      if (op.ripple) pushed = pushForwardFrom(out, ins + 1);
      return { sched: out, idx: ins, pushed: pushed, absorbed: 0, pullInfo: null, overlaps: overlapsAt(out, ins) };
    }
    if (op.kind === 'edit') return applyEditOp(sched, op.blockId, op.form, op.ripple);
    if (op.kind === 'delete') {
      var di = -1; for (var i = 0; i < sched.length; i++) if (sched[i].id === op.blockId) { di = i; break; }
      if (di < 0) return null;
      var res = simulateDeletePull(sched, di, op.ripple);
      return { sched: res.sched, idx: di, pulled: res.pulled, pushed: 0, absorbed: 0, pullInfo: null, overlaps: [] };
    }
    return null;
  }
  // op 적용으로 (대상·새 블록을 빼고) 내용·시각이 달라진 다른 블록 id 목록
  function affectedIds(before, after, op) {
    var skip = {};
    if (op.kind === 'edit' || op.kind === 'delete') skip[op.blockId] = 1;
    if (op.kind === 'add' && op.block) skip[op.block.id] = 1;
    var bm = {}; before.forEach(function (b) { bm[b.id] = b; });
    var am = {}; after.forEach(function (b) { am[b.id] = b; });
    var ids = [];
    Object.keys(am).forEach(function (id) {
      if (skip[id]) return;
      if (!bm[id] || !sameBlock(bm[id], am[id])) ids.push(id);
    });
    return ids;
  }
  // 편집을 시작한 뒤 다른 탭이 같은 블록(또는 밀기에 영향을 받는 범위)을 바꿨는지 확인
  function detectConflict(base, latest, op, rb, rn) {
    if (!rb || !rn) return { kind: 'gone' };
    if (op.kind === 'edit' || op.kind === 'delete') {
      var bb = findInSched(base, op.blockId), lb = findInSched(latest, op.blockId);
      if (bb && !lb) return { kind: 'gone', title: bb.title };
      if (bb && lb && !sameBlock(bb, lb)) {
        return { kind: 'same', title: lb.title, latest: Object.assign({}, lb), mine: Object.assign({}, rb.sched[rb.idx] || bb) };
      }
    }
    var ids = affectedIds(base, rb.sched, op), hit = [];
    for (var i = 0; i < ids.length; i++) {
      var id = ids[i];
      var lb2 = findInSched(latest, id), bb2 = findInSched(base, id);
      if (!lb2) { hit.push({ id: id, title: bb2 ? bb2.title : id, gone: true }); continue; }
      if (!bb2 || !sameBlock(bb2, lb2)) hit.push({ id: id, title: lb2.title, gone: false });
    }
    if (hit.length) return { kind: 'range', items: hit };
    return null;
  }

  /* ---------- v12: 커스텀 시간 선택기 (hbTimePicker) ----------
     안드로이드 기본 시간 입력(time) 팝업(작은 삭제·취소·설정 · 청록색) 대신
     앱과 같은 따뜻한 오렌지 톤의 크고 누르기 편한 자체 시간 선택기를 모달로 띄운다. */
  function fmtKoHM(m) {
    m = ((Math.round(m) % 1440) + 1440) % 1440;
    var h = Math.floor(m / 60), mi = m % 60;
    var h12 = h % 12; if (h12 === 0) h12 = 12;
    return (h < 12 ? '오전' : '오후') + ' ' + h12 + ':' + pad(mi);
  }
  function tpParts(total) {
    var h = Math.floor(total / 60), mi = total % 60;
    return { ap: h < 12 ? 'am' : 'pm', h12: (h % 12) || 12, mm: mi };
  }
  function tpParseDirect(raw) {
    var s = String(raw == null ? '' : raw).trim().replace(/\s+/g, '');
    if (!s) return null;
    var h = -1, mi = -1, m;
    if ((m = /^(\d{1,2}):(\d{1,2})$/.exec(s))) { h = +m[1]; mi = +m[2]; }
    else if ((m = /^(\d{3,4})$/.exec(s))) { h = +s.slice(0, s.length - 2); mi = +s.slice(-2); }
    else if ((m = /^(\d{1,2})$/.exec(s))) { h = +m[1]; mi = 0; }
    else return null;
    if (h > 23 || mi > 59) return null;
    return h * 60 + mi;
  }
  function openTimePicker(initialMins, onPick, kicker) {
    var st = { total: clamp(Math.round(initialMins == null ? 420 : initialMins), 0, 1439), direct: false, err: '' };
    var kick = kicker || '🕐 시작 시간 고르기';
    var hourBtns = '', minBtns = '';
    for (var hi = 1; hi <= 12; hi++) {
      hourBtns += '<button type="button" class="tp-h" data-tph="' + hi + '" aria-label="' + hi + '시" aria-pressed="false">' + hi + '</button>';
    }
    for (var mj = 0; mj < 60; mj += 5) {
      var mmStr = pad(mj);
      minBtns += '<button type="button" class="tp-m" data-tpm="' + mmStr + '" aria-label="' + mj + '분" aria-pressed="false">' + mmStr + '</button>';
    }
    function html() {
      return '<div class="sheet-grip"></div>' +
        '<div class="tp-head">' +
          '<div class="tp-head-txt"><div class="tp-kicker">' + esc(kick) + '</div>' +
            '<div class="tp-preview" aria-live="polite"><b id="tpBig">' + fmtKoHM(st.total) + '</b><span class="tp-preview-24" id="tpSmall">' + fmtHM(st.total) + '</span></div></div>' +
          '<span class="tp-clock" aria-hidden="true">⏰</span>' +
        '</div>' +
        '<div class="tp-sec-label">오전 · 오후</div>' +
        '<div class="tp-ap-row" role="group" aria-label="오전 오후 선택">' +
          '<button type="button" class="tp-ap" data-tpap="am" aria-pressed="false">🌅 오전</button>' +
          '<button type="button" class="tp-ap" data-tpap="pm" aria-pressed="false">🌙 오후</button>' +
        '</div>' +
        '<div class="tp-sec-label">시 <small>1~12</small></div>' +
        '<div class="tp-grid" id="tpHours" role="group" aria-label="시 선택">' + hourBtns + '</div>' +
        '<div class="tp-sec-label">분 <small>5분 단위 · −1분/+1분으로 1분까지</small></div>' +
        '<div class="tp-grid" id="tpMins" role="group" aria-label="분 선택">' + minBtns + '</div>' +
        '<div class="tp-adj">' +
          '<button type="button" id="tpMinus1" aria-label="1분 앞당기기">−1분</button>' +
          '<button type="button" id="tpPlus1" aria-label="1분 늦추기">+1분</button>' +
        '</div>' +
        '<button type="button" class="tp-direct-toggle" id="tpDirectToggle" aria-expanded="false">⌨️ 직접 입력 (24시간 HH:MM)</button>' +
        '<div class="tp-direct-row" id="tpDirectRow" hidden>' +
          '<input type="text" id="tpDirectInput" class="f-input tp-direct-input" inputmode="numeric" autocomplete="off" maxlength="5" placeholder="예) 19:30" aria-label="24시간 형식으로 직접 입력">' +
          '<button type="button" class="btn btn-soft tp-direct-apply" id="tpDirectApply">적용</button>' +
        '</div>' +
        '<div class="tp-direct-err" id="tpDirectErr" aria-live="polite"></div>' +
        '<div class="tp-actions">' +
          '<button type="button" class="btn tp-cancel" data-mclose="1" id="tpCancel">취소</button>' +
          '<button type="button" class="btn btn-primary tp-confirm" id="tpSet">설정</button>' +
        '</div>';
    }
    function paint(root) {
      var p = tpParts(st.total);
      var big = $('#tpBig', root), small = $('#tpSmall', root);
      if (big) big.textContent = fmtKoHM(st.total);
      if (small) small.textContent = fmtHM(st.total);
      $$('[data-tpap]', root).forEach(function (b) { var on = b.dataset.tpap === p.ap; b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      $$('.tp-h', root).forEach(function (b) { var on = +b.dataset.tph === p.h12; b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      $$('.tp-m', root).forEach(function (b) { var on = +b.dataset.tpm === p.mm; b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      var err = $('#tpDirectErr', root); if (err) err.textContent = st.err;
    }
    pushModal({
      id: 'hbTimePicker',
      cls: 'time-sheet',
      html: html,
      bind: function (root) {
        function cur() { return tpParts(st.total); }
        function setHM(h24, mm) { st.total = clamp(h24 * 60 + mm, 0, 1439); st.err = ''; paint(root); }
        $$('[data-tpap]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var p = cur(); var h = (p.h12 === 12 ? 0 : p.h12) + (b.dataset.tpap === 'pm' ? 12 : 0); setHM(h, p.mm);
          });
        });
        $$('.tp-h', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var p = cur(); var h12 = +b.dataset.tph; var h = (h12 === 12 ? 0 : h12) + (p.ap === 'pm' ? 12 : 0); setHM(h, p.mm);
          });
        });
        $$('.tp-m', root).forEach(function (b) {
          b.addEventListener('click', function () { var h = Math.floor(st.total / 60); setHM(h, +b.dataset.tpm); });
        });
        var m1 = $('#tpMinus1', root); if (m1) m1.addEventListener('click', function () { st.total = (st.total + 1439) % 1440; st.err = ''; paint(root); });
        var p1 = $('#tpPlus1', root); if (p1) p1.addEventListener('click', function () { st.total = (st.total + 1) % 1440; st.err = ''; paint(root); });
        var dt = $('#tpDirectToggle', root), dr = $('#tpDirectRow', root), di = $('#tpDirectInput', root);
        function applyDirect(silent) {
          var v = tpParseDirect(di ? di.value : '');
          if (v == null) {
            if (!silent) {
              st.err = '시간을 19:30 처럼 적어 주세요 (24시간)'; var e = $('#tpDirectErr', root); if (e) e.textContent = st.err;
              if (di) { try { di.focus(); } catch (er) {} }
            }
            return false;
          }
          st.total = v; st.err = ''; paint(root); return true;
        }
        if (dt && dr) dt.addEventListener('click', function () {
          st.direct = !st.direct; dr.hidden = !st.direct; dt.setAttribute('aria-expanded', st.direct ? 'true' : 'false');
          if (st.direct && di) { di.value = fmtHM(st.total); st.err = ''; var e = $('#tpDirectErr', root); if (e) e.textContent = ''; try { di.focus(); di.select(); } catch (er) {} }
        });
        if (di) di.addEventListener('input', function () { if (tpParseDirect(di.value) != null) applyDirect(true); });
        if (di) di.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); applyDirect(false); } });
        var da = $('#tpDirectApply', root); if (da) da.addEventListener('click', function () { applyDirect(false); });
        var setBtn = $('#tpSet', root);
        if (setBtn) setBtn.addEventListener('click', function () { var v = st.total, cb = onPick; popModal(); if (cb) { try { cb(v); } catch (e) {} } });
        paint(root);
      }
    });
  }

  /* ---------- 빠른 편집 시트 ---------- */
  function openEditSheet(opts) {
    var mode = opts.mode || S.mode;
    var ctx = opts.ctx || 'kid'; // kid | parentRemote | parentLocal
    var srcSched;
    if (ctx === 'parentRemote') srcSched = (FAM.mirror && FAM.mirror.scheds && FAM.mirror.scheds[mode]) ? FAM.mirror.scheds[mode].map(function (b) { return Object.assign({}, b); }) : [];
    else srcSched = getSched(mode);
    var isNew = !opts.blockId;
    var isCopy = false;         // 편집 시트에서 [복사]를 누르면 이 시트가 '복사본 추가' 시트로 바뀐다
    var copyRipple = false;     // 복사본 시트의 '뒤 일정 자동 밀기'는 항상 꺼진 상태로 시작
    var origIdx = -1;
    if (!isNew) { for (var i = 0; i < srcSched.length; i++) if (srcSched[i].id === opts.blockId) origIdx = i; }
    if (!isNew && origIdx < 0) { toast('블록을 찾지 못했어요'); return; }
    var form;
    if (isNew) {
      var st = 540;
      var lastEnd = 0;
      srcSched.forEach(function (b) { if (blockEnd(b) <= 1440 && blockEnd(b) > lastEnd) lastEnd = blockEnd(b); });
      if (lastEnd && lastEnd + 30 <= 1439) st = Math.ceil((lastEnd + 5) / 5) * 5;
      form = { id: uid('n'), start: st, dur: 30, title: '', tag: '생활', link: '', memo: '', fixed: false };
    } else {
      form = Object.assign({}, srcSched[origIdx]);
    }
    var errMsg = '';
    var conflict = null;
    var conflictFor = 'save';  // 충돌 뒤 [내 내용으로 저장]이 어느 동작(저장/삭제)을 다시 시도할지

    function conflictHTML() {
      if (!conflict) return '';
      if (conflict.kind === 'same') {
        var m = conflict.mine || {}, l = conflict.latest || {};
        return '<div class="edit-conflict" id="editConflict" role="alert">' +
          '<b>⚠️ 다른 탭에서 이 블록을 먼저 바꿨어요</b>' +
          '<p>다른 탭: “' + esc(l.title) + '” · ' + fmtHM(l.start) + '–' + fmtEnd(blockEnd(l)) + ' · ' + fmtDur(l.dur) + '</p>' +
          '<p>내 입력: “' + esc(m.title) + '” · ' + fmtHM(m.start) + '–' + fmtEnd(blockEnd(m)) + ' · ' + fmtDur(m.dur) + '</p>' +
          '<div class="conflict-btns"><button type="button" class="btn btn-soft btn-sm" id="conflictReload">다른 탭 내용 불러오기</button>' +
          '<button type="button" class="btn btn-primary btn-sm" id="conflictForce">내 내용으로 덮어쓰기</button></div></div>';
      }
      if (conflict.kind === 'range') {
        var names = (conflict.items || []).map(function (x) { return '‘' + esc(x.title) + '’'; }).join(', ');
        return '<div class="edit-conflict" id="editConflict" role="alert">' +
          '<b>⚠️ 다른 탭에서 바뀐 일정이 있어요</b>' +
          '<p>밀려나는 범위와 겹쳐요: ' + names + '</p>' +
          '<p>저장하면 최신 일정에 내 변경을 다시 계산해 반영해요.</p>' +
          '<div class="conflict-btns"><button type="button" class="btn btn-soft btn-sm" id="conflictReload">다른 탭 내용 불러오기</button>' +
          '<button type="button" class="btn btn-primary btn-sm" id="conflictForce">최신 일정에 내 변경 저장</button></div></div>';
      }
      if (conflict.kind === 'gone') {
        return '<div class="edit-conflict" id="editConflict" role="alert">' +
          '<b>⚠️ 다른 탭에서 이 블록을 지웠어요</b>' +
          '<p>“' + esc(conflict.title || '') + '” 블록을 다른 탭에서 먼저 삭제했어요.</p>' +
          '<div class="conflict-btns"><button type="button" class="btn btn-soft btn-sm" data-mclose="1">닫기</button>' +
          '<button type="button" class="btn btn-primary btn-sm" id="conflictForce">새 블록으로 저장</button></div></div>';
      }
      return '';
    }

    function render() {
      var tg = tagOf(form.tag);
      var html = '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">' + (isCopy ? '복사본 추가' : (isNew ? '＋ 블록 추가' : '일정 편집')) + '</h2>' +
        (isCopy ? '<p class="copy-note" id="copyNote">복사한 일정이에요 — 원하는 시간을 골라 저장하세요</p>' : '') +
        '<p class="sheet-sub">' + MODE_MAP[mode].emoji + ' ' + MODE_MAP[mode].name + ' 일과 · ' + (ctx === 'parentRemote' ? '바꾸면 아이 폰에 바로 반영돼요' : '카드를 탭해서 언제든 고칠 수 있어요') + '</p>' +
        '<label class="f-label" for="editTitle">무엇을 하나요?</label>' +
        '<input id="editTitle" class="f-input" type="text" maxlength="40" placeholder="예) 수학 개념·원리 탐구" value="' + esc(form.title) + '" autocomplete="off">' +
        '<div class="f-row">' +
          '<div><label class="f-label" for="editStart">시작 시간</label>' +
            '<button type="button" id="editStart" class="f-input time-btn" value="' + fmtHM(form.start) + '" data-hm="' + fmtHM(form.start) + '" aria-haspopup="dialog" aria-label="시작 시간 고르기 — ' + esc(fmtKoHM(form.start)) + '">' +
              '<span class="time-btn-ico" aria-hidden="true">🕐</span>' +
              '<span class="time-btn-txt"><b class="time-btn-big">' + fmtKoHM(form.start) + '</b><small class="time-btn-24">' + fmtHM(form.start) + '</small></span>' +
              '<span class="time-btn-caret" aria-hidden="true">▾</span>' +
            '</button>' +
            '<input type="hidden" id="editStartVal" value="' + fmtHM(form.start) + '"></div>' +
          '<div><label class="f-label">길이</label><div class="dur-stepper"><button type="button" id="durMinus" aria-label="5분 줄이기">−</button><span id="editDurTxt">' + fmtDur(form.dur) + '</span><button type="button" id="durPlus" aria-label="5분 늘리기">＋</button></div></div>' +
        '</div>' +
        '<div class="dur-chips" id="durChips">' + [15, 20, 25, 30, 40, 50, 60, 70, 90].map(function (n) {
          return '<button type="button" data-dur="' + n + '" class="' + (form.dur === n ? 'active' : '') + '">' + n + '분</button>';
        }).join('') + '</div>' +
        '<div class="f-endnote" id="editEnd"></div>' +
        '<div class="edit-overlap" id="editOverlap" aria-live="polite"></div>' +
        '<label class="f-label">과목 · 활동</label>' +
        '<div class="tag-grid" id="tagGrid">' + TAGS.map(function (t) {
          return '<button type="button" class="tag-pick' + (form.tag === t.name ? ' active' : '') + '" data-tagpick="' + t.name + '" style="--tc:' + t.color + '"><i>' + t.emoji + '</i>' + t.name + '</button>';
        }).join('') + '</div>' +
        '<button type="button" class="btn btn-ghost btn-sm tag-manage-btn" id="editCatManage">🏷️ 과목 추가·관리</button>' +
        '<label class="f-label">학습 링크 (선택)</label>' +
        '<div class="link-picks" id="linkPicks">' + LINK_LIST.slice(0, 6).map(function (l) {
          return '<button type="button" class="link-pick' + (form.link === l.url ? ' active' : '') + '" data-linkpick="' + esc(l.url) + '">' + l.emoji + ' ' + esc(l.name) + '</button>';
        }).join('') + '</div>' +
        '<input id="editLink" class="f-input f-sm" type="url" inputmode="url" placeholder="https://... (비워 두어도 돼요)" value="' + esc(form.link) + '">' +
        '<label class="f-label" for="editMemo">메모 (선택)</label>' +
        '<input id="editMemo" class="f-input" type="text" maxlength="90" placeholder="예) 3분 고민해도 막히면 별표만 치고 넘어가기" value="' + esc(form.memo) + '">' +
        '<label class="ripple-row"><input type="checkbox" id="editRipple" ' + ((isCopy ? copyRipple : settings.ripple) ? 'checked' : '') + '><span class="ripple-txt"><b>뒤 일정 자동 밀기</b><small>시간이 늘어나 다음 블록과 겹치면 뒤 일정을 함께 밀어요</small></span></label>' +
        '<label class="ripple-row fixed-row"><input type="checkbox" id="editFixed" ' + (form.fixed ? 'checked' : '') + '><span class="ripple-txt"><b>🔒 고정 일정</b><small>목표 자동 채우기를 해도 이 블록은 그대로 둬요</small></span></label>' +
        '<div class="edit-err" id="editErr">' + esc(errMsg) + '</div>' +
        conflictHTML() +
        '<div class="sheet-actions">' +
          '<button type="button" class="btn btn-ghost" data-mclose="1">취소</button>' +
          (isNew || isCopy ? '' : '<button type="button" class="btn btn-soft" id="editCopy" aria-label="복사본 추가 시트 열기">복사</button>') +
          (isNew || isCopy ? '' : '<button type="button" class="btn btn-danger-soft" id="editDelete">삭제</button>') +
          '<button type="button" class="btn btn-primary" id="editSave">저장</button>' +
        '</div>';
      return html;
    }
    function paint() { refreshModal(); }
    function showErr(msg) { errMsg = msg || ''; var e = $('#editErr'); if (e) e.textContent = errMsg; }
    function readForm(root) {
      var t = ($('#editTitle', root).value || '').trim();
      if (!t) { showErr('무엇을 하는지 이름을 적어 주세요'); $('#editTitle', root).focus(); return null; }
      var st = parseHM($('#editStart', root).value);
      if (st == null) { showErr('시작 시간을 다시 확인해 주세요'); return null; }
      var link = ($('#editLink', root).value || '').trim();
      if (link) { if (!/^https?:\/\//i.test(link)) link = 'https://' + link; if (!/^https?:\/\/[^\s]+$/i.test(link)) { showErr('링크 주소를 다시 확인해 주세요'); return null; } }
      form.title = t; form.start = st; form.link = link;
      form.memo = ($('#editMemo', root).value || '').trim();
      var fxEl = $('#editFixed', root);
      form.fixed = !!(fxEl && fxEl.checked);
      return { title: t, start: st, link: link, memo: form.memo };
    }
    function syncAll() {
      var startInp = $('#editStart'); if (startInp) { var p = parseHM(startInp.value); if (p != null) form.start = p; }
      var dt = $('#editDurTxt'); if (dt) dt.textContent = fmtDur(form.dur);
      var ee = $('#editEnd'); if (ee) {
        var e = blockEnd(form);
        ee.style.setProperty('--tc', tagOf(form.tag).color);
        ee.innerHTML = '<b>' + fmtHM(form.start) + ' – ' + fmtHM(e) + (e >= 1440 ? ' (다음 날)' : '') + '</b> · ' + fmtDur(form.dur) + ' 블록';
      }
      $$('#durChips [data-dur]').forEach(function (b) { b.classList.toggle('active', +b.dataset.dur === form.dur); });
      $$('#tagGrid .tag-pick').forEach(function (b) { b.classList.toggle('active', b.dataset.tagpick === form.tag); });
      $$('#linkPicks .link-pick').forEach(function (b) { b.classList.toggle('active', b.dataset.linkpick === form.link); });
      // 저장 전 양옆 구간과의 겹침·밀림을 미리 알려 준다(HB-05·HB-06)
      var oh = $('#editOverlap');
      if (oh) {
        var hint = '';
        if (form.title) {
          var ripOn = $('#editRipple') ? $('#editRipple').checked : settings.ripple;
          var opSim = (isNew || isCopy) ? { kind: 'add', block: Object.assign({}, form), ripple: ripOn, isCopy: isCopy }
            : { kind: 'edit', blockId: opts.blockId, form: Object.assign({}, form), ripple: ripOn };
          var sim = applyOpToSched(getSched(mode), opSim);
          if (sim) {
            if (sim.pushed > 0) hint += '⏩ 뒤 일정이 ' + sim.pushed + '분 밀려요. ';
            if (sim.overlaps && sim.overlaps.length) hint += '⚠️ ' + sim.overlaps.map(function (x) { return '‘' + x.title + '’와 ' + x.min + '분'; }).join(', ') + ' 겹쳐요 — 저장하면 시간표에 나란히 보여요.';
          }
        }
        oh.textContent = hint;
        oh.classList.toggle('show', !!hint);
      }
    }
    function reloadLatestForm() {
      srcSched = getSched(mode);
      origIdx = -1;
      for (var k = 0; k < srcSched.length; k++) if (srcSched[k].id === opts.blockId) origIdx = k;
      conflict = null; conflictFor = 'save';
      if (!isNew && !isCopy && origIdx >= 0) form = Object.assign({}, srcSched[origIdx]);
      errMsg = '';
      refreshModal();
    }
    function saveLabel() { return isCopy ? '블록을 복사했어요' : (isNew ? '블록을 추가했어요' : '일정을 고쳤어요'); }

    function trySave(force) {
      var root = $('#modalRoot');
      if (!readForm(root)) return;
      var ripple = $('#editRipple', root).checked;
      if (!isCopy) { settings.ripple = ripple; saveSettings(); }
      var op;
      if (isNew || isCopy) {
        var nb = Object.assign({}, form);
        if (isCopy) nb.id = uid('copy');
        op = { kind: 'add', block: nb, ripple: ripple, isCopy: isCopy };
      } else {
        op = { kind: 'edit', blockId: opts.blockId, form: Object.assign({}, form), ripple: ripple };
      }
      var label = saveLabel();
      if (ctx === 'parentRemote') {
        var rr = applyOpToSched(srcSched, op);
        if (!rr) { showErr('블록을 찾지 못했어요'); return; }
        if (FAM.mirror && FAM.mirror.scheds) FAM.mirror.scheds[mode] = rr.sched;
        if (!famSend({ t: 'edit', mode: mode, sched: rr.sched })) { showErr('아이 폰과 연결이 끊겨 보내지 못했어요. 다시 연결한 뒤 시도해 주세요.'); return; }
        popModal();
        renderTab();
        toast(label + ' · 아이 폰에 바로 보냈어요 ✓', null, null, 2600);
        return;
      }
      // HB-01: 저장 직전에 최신 일정을 다시 읽어, 최신 일정에 내 변경을 적용한다(다른 탭의 변경 보존)
      var latest = getSched(mode);
      var rb = applyOpToSched(srcSched, op), rn = applyOpToSched(latest, op);
      if (!rn || !rb) { conflict = { kind: 'gone', title: form.title }; conflictFor = 'save'; errMsg = ''; refreshModal(); return; }
      if (!force) {
        var cf = detectConflict(srcSched, latest, op, rb, rn);
        if (cf) { conflict = cf; conflictFor = 'save'; errMsg = ''; refreshModal(); return; }
      }
      conflict = null; errMsg = '';
      var before = scheduleSnapshotForUndo(mode);
      // HB-02: 실제로 저장에 성공했을 때만 창을 닫고 성공 안내를 띄운다
      if (!saveSched(mode, rn.sched)) {
        errMsg = (isQuotaErr() ? '저장 공간이 부족해 저장하지 못했어요.' : '저장하지 못했어요.') + ' 기기 공간을 조금 비운 뒤 다시 [저장]을 눌러 주세요. 입력한 내용은 이 창에 그대로 보관돼 있어요.';
        var ee = $('#editErr'); if (ee) ee.textContent = errMsg;
        notifySaveFail('저장하지');
        return;
      }
      pushUndo(label, mode, before);
      popModal();
      var pullAct = rn.pullInfo ? makePullAction(mode, rn.pullInfo.nextId, rn.pullInfo.min, rn.pullInfo.origNextDur) : null;
      renderTab();
      if (ctx === 'parentLocal') {
        undoToast(label + ' · ‘아이 폰’으로 바꾸면 그대로 보여요', pullAct);
        return;
      }
      if (mode !== S.mode) return;
      if (rn.overlaps && rn.overlaps.length) {
        toast(label + ' · ‘' + rn.overlaps[0].title.slice(0, 12) + '’와 ' + rn.overlaps[0].min + '분 겹쳐 나란히 표시돼요', pullAct ? null : '되돌리기', pullAct ? null : doUndo, 7000, pullAct);
      } else {
        undoToast(label, pullAct);
      }
    }

    function tryDelete(force) {
      var root = $('#modalRoot');
      var ripple = $('#editRipple', root).checked;
      settings.ripple = ripple; saveSettings();
      var op = { kind: 'delete', blockId: opts.blockId, ripple: ripple };
      if (ctx === 'parentRemote') {
        var rr = applyOpToSched(srcSched, op);
        if (!rr) { showErr('블록을 찾지 못했어요'); return; }
        if (FAM.mirror && FAM.mirror.scheds) FAM.mirror.scheds[mode] = rr.sched;
        if (!famSend({ t: 'edit', mode: mode, sched: rr.sched })) { showErr('아이 폰과 연결이 끊겨 보내지 못했어요.'); return; }
        popModal(); renderTab();
        toast((rr.pulled > 0 ? ('블록을 지우고 뒤 일정을 ' + rr.pulled + '분 당겼어요') : '블록을 삭제했어요') + ' · 아이 폰에 바로 보냈어요 ✓', null, null, 2600);
        return;
      }
      var latest = getSched(mode);
      var rb = applyOpToSched(srcSched, op), rn = applyOpToSched(latest, op);
      if (!rn) { popModal(); renderTab(); toast('이미 다른 탭에서 지운 블록이에요', null, null, 2600); return; }
      if (!rb) { conflict = { kind: 'gone', title: form.title }; conflictFor = 'delete'; errMsg = ''; refreshModal(); return; }
      if (!force) {
        var cf = detectConflict(srcSched, latest, op, rb, rn);
        if (cf) { conflict = cf; conflictFor = 'delete'; errMsg = ''; refreshModal(); return; }
      }
      conflict = null; errMsg = '';
      var before = scheduleSnapshotForUndo(mode);
      if (!saveSched(mode, rn.sched)) {
        errMsg = (isQuotaErr() ? '저장 공간이 부족해 삭제하지 못했어요.' : '삭제하지 못했어요.') + ' 기기 공간을 조금 비운 뒤 다시 시도해 주세요.';
        var ee = $('#editErr'); if (ee) ee.textContent = errMsg;
        notifySaveFail('삭제하지');
        return;
      }
      var dl = rn.pulled > 0 ? ('블록을 지우고 뒤 일정을 ' + rn.pulled + '분 당겼어요') : '블록을 삭제했어요';
      pushUndo(dl, mode, before);
      popModal();
      renderTab();
      if (ctx === 'parentLocal') { undoToast(dl + ' · ‘아이 폰’으로 바꾸면 그대로 보여요'); return; }
      if (mode === S.mode) undoToast(dl);
    }

    pushModal({
      id: 'edit',
      cls: 'edit-sheet',
      html: render,
      bind: function (root) {
        var titleInp = $('#editTitle', root); if (titleInp) titleInp.addEventListener('input', function () { form.title = titleInp.value; });
        var startBtn = $('#editStart', root);
        if (startBtn) {
          var applyStartBtn = function () {
            var p = parseHM(startBtn.value); if (p == null) return;
            form.start = p;
            var hm = fmtHM(p), hv = $('#editStartVal', root); if (hv) hv.value = hm;
            startBtn.dataset.hm = hm;
            var bEl = $('.time-btn-big', startBtn), sEl = $('.time-btn-24', startBtn);
            if (bEl) bEl.textContent = fmtKoHM(p);
            if (sEl) sEl.textContent = hm;
            startBtn.setAttribute('aria-label', '시작 시간 고르기 — ' + fmtKoHM(p));
            syncAll();
          };
          startBtn.addEventListener('input', applyStartBtn);
          startBtn.addEventListener('change', applyStartBtn);
          startBtn.addEventListener('click', function () {
            openTimePicker(form.start, function (mins) {
              form.start = mins;
              var b2 = $('#editStart');
              if (b2) {
                b2.value = fmtHM(mins); b2.dataset.hm = fmtHM(mins);
                try { b2.dispatchEvent(new Event('change', { bubbles: true })); } catch (e) {}
              } else { syncAll(); }
            });
          });
        }
        var minus = $('#durMinus', root), plus = $('#durPlus', root);
        if (minus) minus.addEventListener('click', function () { form.dur = clamp(form.dur - 5, 5, 1440); syncAll(); });
        if (plus) plus.addEventListener('click', function () { form.dur = clamp(form.dur + 5, 5, 1440); syncAll(); });
        $$('#durChips [data-dur]', root).forEach(function (b) { b.addEventListener('click', function () { form.dur = +b.dataset.dur; syncAll(); }); });
        $$('#tagGrid .tag-pick', root).forEach(function (b) { b.addEventListener('click', function () { form.tag = b.dataset.tagpick; syncAll(); }); });
        $$('#linkPicks .link-pick', root).forEach(function (b) {
          b.addEventListener('click', function () {
            form.link = (form.link === b.dataset.linkpick) ? '' : b.dataset.linkpick;
            var li = $('#editLink', root); if (li) li.value = form.link;
            syncAll();
          });
        });
        var linkInp = $('#editLink', root); if (linkInp) linkInp.addEventListener('input', function () {
          form.link = linkInp.value; $$('#linkPicks .link-pick', root).forEach(function (b) { b.classList.toggle('active', b.dataset.linkpick === form.link); });
        });
        var memoInp = $('#editMemo', root); if (memoInp) memoInp.addEventListener('input', function () { form.memo = memoInp.value; });
        var rip = $('#editRipple', root); if (rip) rip.addEventListener('change', function () {
          if (isCopy) { copyRipple = rip.checked; syncAll(); return; }  // 복사본 시트의 체크는 이번 저장에만 적용(전역 설정은 유지)
          settings.ripple = rip.checked; saveSettings(); syncAll();
        });
        var fx = $('#editFixed', root); if (fx) fx.addEventListener('change', function () { form.fixed = fx.checked; });
        var tcm = $('#editCatManage', root); if (tcm) tcm.addEventListener('click', function () {
          var nmEl = $('#editTitle', root); if (nmEl) form.title = nmEl.value;
          openCatsSheet();
        });
        var saveBtn = $('#editSave', root);
        if (saveBtn) saveBtn.addEventListener('click', function () { trySave(false); });
        var copyBtn = $('#editCopy', root);
        if (copyBtn) copyBtn.addEventListener('click', function () {
          if (!readForm(root)) return;
          // 바로 꽂아 넣지 않고 원본은 그대로 둔 채, 지금 내용이 채워진 '복사본 추가' 시트를 연다.
          var baseOrig = findInSched(srcSched, opts.blockId) || srcSched[origIdx] || form;
          var cur = Object.assign({}, baseOrig, form);
          var cstart = blockEnd(cur);
          if (cstart + cur.dur > 1440) cstart = Math.max(0, 1440 - cur.dur);  // 24:00을 넘으면 끝을 24:00에 맞춤
          cstart = clamp(cstart, 0, 1439);
          isCopy = true;
          copyRipple = false;
          conflict = null; errMsg = '';
          form = { id: uid('copy'), start: cstart, dur: cur.dur, title: cur.title, tag: cur.tag, link: cur.link || '', memo: cur.memo || '', fixed: !!cur.fixed };
          refreshModal();
        });
        var delBtn = $('#editDelete', root);
        if (delBtn) delBtn.addEventListener('click', function () { tryDelete(false); });
        var cfReload = $('#conflictReload', root);
        if (cfReload) cfReload.addEventListener('click', function () { reloadLatestForm(); });
        var cfForce = $('#conflictForce', root);
        if (cfForce) cfForce.addEventListener('click', function () {
          if (conflict && conflict.kind === 'gone') {
            srcSched = getSched(mode); isCopy = false; isNew = true; form.id = uid('n');
            conflict = null; errMsg = ''; refreshModal(); return;
          }
          if (conflictFor === 'delete') tryDelete(true); else trySave(true);
        });
        syncAll();
      }
    });
  }

  function commitSchedule(mode, newSched, label, ctx, pullInfo) {
    if (ctx === 'parentRemote') {
      if (FAM.mirror && FAM.mirror.scheds) FAM.mirror.scheds[mode] = newSched;
      if (!famSend({ t: 'edit', mode: mode, sched: newSched })) { toast('아이 폰과 연결이 끊겨 보내지 못했어요', null, null, 3000); return false; }
      renderTab();
      toast(label + ' · 아이 폰에 바로 보냈어요 ✓', null, null, 2600);
      return true;
    }
    var before = scheduleSnapshotForUndo(mode);
    // HB-02: 저장에 성공했을 때만 되돌리기·성공 안내·화면 갱신
    if (!saveSched(mode, newSched)) {
      notifySaveFail('저장하지');
      if (mode === S.mode || S.tab === 'family') renderTab();
      return false;
    }
    pushUndo(label, mode, before);
    var pullAct = pullInfo ? makePullAction(mode, pullInfo.nextId, pullInfo.min, pullInfo.origNextDur) : null;
    if (ctx === 'parentLocal') {
      renderTab();
      undoToast(label + ' · ‘아이 폰’으로 바꾸면 그대로 보여요', pullAct);
      return true;
    }
    renderTab();
    if (mode === S.mode) undoToast(label, pullAct);
    return true;
  }

  /* ---------- 추천 일과 시트 ---------- */
  function presetStats(preset) {
    var math = 0, study = 0;
    preset.blocks.forEach(function (b) { if (b.tag === '수학') math += b.dur; if (tagOf(b.tag).study) study += b.dur; });
    return { math: math, study: study, count: preset.blocks.length };
  }
  function openPresetSheet(ctx, mode) {
    mode = mode || S.mode;
    var html = '<div class="sheet-grip"></div>' +
      '<h2 class="sheet-title">🔥 추천 일과 고르기</h2>' +
      '<p class="sheet-sub">' + MODE_MAP[mode].emoji + ' ' + MODE_MAP[mode].name + ' 일과에 불러와요. 불러온 뒤에도 드래그·길이 조절로 얼마든지 고칠 수 있어요.</p>' +
      '<div class="preset-list">' + PRESETS.map(function (p) {
        var st = presetStats(p);
        return '<button class="preset-card" data-preset="' + p.id + '">' +
          '<div class="preset-top"><span class="preset-emoji">' + p.emoji + '</span><div class="preset-name"><b>' + p.name + '</b>' + (p.badge ? '<span class="badge">' + p.badge + '</span>' : '') + '</div><span class="preset-go">불러오기 ›</span></div>' +
          '<div class="preset-stats"><span class="chip math-chip">📐 수학 ' + fmtDur(st.math) + '</span><span class="chip">📚 공부 ' + fmtDur(st.study) + '</span><span class="chip">🧱 ' + st.count + '블록</span></div>' +
          '<p class="preset-desc">' + esc(p.desc) + '</p>' +
          '</button>';
      }).join('') + '</div>' +
      '<p class="privacy-note" style="margin-top:10px">불러오면 지금 일과는 새 일과로 바뀌고, 일정 화면 위의 ‘↩️ 되돌리기’ 버튼으로 언제든 되돌릴 수 있어요.</p>';
    pushModal({
      id: 'preset',
      html: function () { return html; },
      bind: function (root) {
        $$('.preset-card', root).forEach(function (btn) {
          btn.addEventListener('click', function () {
            var p = null; PRESETS.forEach(function (x) { if (x.id === btn.dataset.preset) p = x; });
            if (!p) return;
            var newSched = blocksFrom(p.blocks, p.id + '-' + Date.now().toString(36).slice(-3));
            popModal();
            commitSchedule(mode, newSched, p.emoji + ' ' + p.name + ' 일과를 불러왔어요', ctx);
          });
        });
      }
    });
  }

  /* ---------- 정리 ⋯ 메뉴 ---------- */
  function gapTotalOf(sched) {
    var g = 0, runEnd = 0;
    for (var i = 0; i < sched.length; i++) {
      if (i > 0) { var gg = sched[i].start - runEnd; if (gg > 0) g += gg; }
      if (blockEnd(sched[i]) > runEnd) runEnd = blockEnd(sched[i]);
    }
    return g;
  }
  // 첫 블록의 시작 시각은 그대로 두고, 시작 시각 순서대로 모든 블록을 앞 블록 끝에 빈틈 없이 붙인다.
  function packBlocksTight(mode) {
    var sched = getSched(mode);
    if (sched.length < 2) { toast('블록이 2개 이상 있어야 빈틈을 정리할 수 있어요', null, null, 2400); return; }
    var gaps = gapTotalOf(sched);
    if (gaps <= 0) { toast('이미 빈틈 없이 붙어 있어요', null, null, 2400); return; }
    var before = scheduleSnapshotForUndo(mode);
    var ordered = sched.map(function (b, i) { return { b: b, i: i }; })
      .sort(function (x, y) { return (x.b.start - y.b.start) || (x.i - y.i); })
      .map(function (x) { return Object.assign({}, x.b); });
    var runEnd = ordered[0].start + ordered[0].dur;
    for (var k = 1; k < ordered.length; k++) {
      ordered[k].start = clamp(runEnd, 0, 1439);
      if (ordered[k].start + ordered[k].dur > runEnd) runEnd = ordered[k].start + ordered[k].dur;
    }
    if (!saveSched(mode, ordered)) { notifySaveFail('저장하지'); return; }
    pushUndo('빈틈 없이 위로 당겼어요', mode, before);
    if (mode === S.mode || S.tab === 'family') renderTab(); else updateUndoBtn();
    undoToast('빈틈 없이 위로 당겼어요 · ' + gaps + '분 메움');
  }
  function shiftAllBlocks(mode, delta) {
    var sched = getSched(mode);
    if (!sched.length) { toast('블록이 없어요'); return; }
    var before = scheduleSnapshotForUndo(mode);
    var out = sched.map(function (b) { return Object.assign({}, b, { start: clamp(b.start + delta, 0, 1439) }); });
    if (!saveSched(mode, out)) { notifySaveFail('저장하지'); return; }
    pushUndo('하루 시작 시간을 ' + (delta < 0 ? Math.abs(delta) + '분 앞당겼어요' : delta + '분 미뤘어요'), mode, before);
    renderTab();
    undoToast((delta < 0 ? '⏪ ' + Math.abs(delta) + '분 앞당겼어요' : '⏩ ' + delta + '분 미뤘어요') + ' · 첫 블록 ' + fmtHM(out[0].start));
  }
  function openMenuSheet() {
    var mode = S.mode;
    function html() {
      var sched = getSched(mode);
      var first = sched.length ? sched[0].start : 450;
      var gaps = gapTotalOf(sched);
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">⋯ 정리</h2>' +
        '<p class="sheet-sub">' + MODE_MAP[mode].emoji + ' ' + MODE_MAP[mode].name + ' 일과 · ' + sched.length + '블록</p>' +
        '<div class="menu-block">' +
          '<div class="menu-title">하루 시작 시간 일괄 이동</div>' +
          '<div class="menu-sub">지금 첫 블록 <b>' + fmtHM(first) + '</b> — 모든 블록을 한 번에 옮겨요 (이른 시간도 자유롭게!)</div>' +
          '<div class="shift-grid">' +
            '<button class="btn btn-ghost" data-shift="-30">−30분</button>' +
            '<button class="btn btn-ghost" data-shift="-10">−10분</button>' +
            '<button class="btn btn-soft" data-shift="10">＋10분</button>' +
            '<button class="btn btn-soft" data-shift="30">＋30분</button>' +
          '</div>' +
        '</div>' +
        '<div class="menu-block">' +
          '<div class="menu-title">🪄 빈틈 없이 위로 당기기</div>' +
          '<div class="menu-sub">첫 블록 <b>' + fmtHM(first) + '</b> 시작은 그대로 두고, 사이 빈틈 <b>' + gaps + '분</b>을 모두 메워 차례로 붙여요</div>' +
          '<button class="btn btn-soft btn-block" id="menuTighten" style="min-height:46px">빈틈 없이 위로 당기기</button>' +
        '</div>' +
        '<div class="menu-list">' +
          '<button class="menu-item" id="menuAlarm" data-hn-entry hidden><span>📱</span><div><b>앱 알람 설정</b><small>알림 허용 · 정확한 알람 · 배터리 최적화 예외</small></div><em>›</em></button>' +
          '<button class="menu-item" id="menuBackup"><span>📦</span><div><b>백업 내보내기 · 불러오기</b><small>일정·세트·과목·목표·기록을 코드·파일로 보관하고 되돌리기</small></div><em>›</em></button>' +
          '<button class="menu-item" id="menuPreset"><span>🔥</span><div><b>추천 일과 불러오기</b><small>올인원 · 표준 집중 · 여유형</small></div><em>›</em></button>' +
          '<button class="menu-item" id="menuReset"><span>🔒</span><div><b>이 모드 일과 처음 상태로 초기화</b><small>보호자 확인이 필요해요</small></div><em>›</em></button>' +
          '<button class="menu-item" id="menuClearLog"><span>🔒</span><div><b>오늘 완료·별점 기록 지우기</b><small>보호자 확인이 필요해요</small></div><em>›</em></button>' +
        '</div>' +
        '<button class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:12px">닫기</button>';
    }
    pushModal({
      id: 'menu',
      html: html,
      bind: function (root) {
        $$('[data-shift]', root).forEach(function (b) {
          b.addEventListener('click', function () { shiftAllBlocks(mode, +b.dataset.shift); refreshModal(); });
        });
        var mt = $('#menuTighten', root);
        if (mt) mt.addEventListener('click', function () { popModal(); packBlocksTight(mode); });
        var mp = $('#menuPreset', root); if (mp) mp.addEventListener('click', function () { popModal(); openPresetSheet('kid', mode); });
        var mbk = $('#menuBackup', root); if (mbk) mbk.addEventListener('click', function () { popModal(); openBackupSheet(); });
        var mr = $('#menuReset', root);
        if (mr) mr.addEventListener('click', function () {
          requireGuardian('일과 초기화는 보호자 확인이 필요해요', function () {
            var beforeR = scheduleSnapshotForUndo(mode);
            if (!saveSched(mode, defaultSched(mode))) { popModal(); notifySaveFail('저장하지'); return; }
            popModal();
            pushUndo('일과를 처음 상태로 되돌렸어요', mode, beforeR);
            renderTab();
            undoToast('일과를 처음 상태로 되돌렸어요');
          });
        });
        var mc = $('#menuClearLog', root);
        if (mc) mc.addEventListener('click', function () {
          requireGuardian('오늘 기록을 지우려면 보호자 확인이 필요해요', function () {
            if (!saveLog(mode, null, {})) { notifySaveFail('기록을 지우지'); return; }
            statsClearMode(mode);
            popModal(); renderTab();
            toast('오늘 완료·별점 기록을 지웠어요');
          });
        });
      }
    });
  }

  /* ---------- v12: 📦 백업 내보내기 · 불러오기 시트 ----------
     hb:* 로 시작하는 localStorage 키를 통째로 { app:'jansori-scheduler', version:2, exportedAt, data } JSON으로
     내보내고, 검증·확인을 거쳐 되돌린다. 부모 목소리 녹음(IndexedDB)은 용량이 커서 백업 JSON에 넣지 않고 안내만 한다. */
  function hbKeysInStorage() {
    var keys = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf('hb:') === 0) keys.push(k);
      }
    } catch (e) {}
    return keys;
  }
  function collectHbStorage() {
    var data = {};
    hbKeysInStorage().forEach(function (k) {
      try { var v = localStorage.getItem(k); if (v != null) data[k] = v; } catch (e) {}
    });
    return data;
  }
  function buildBackupObj() {
    return { app: 'jansori-scheduler', version: 2, exportedAt: new Date().toISOString(), data: collectHbStorage() };
  }
  function parseBackupText(text) {
    var raw = String(text == null ? '' : text).replace(/^\uFEFF/, '').trim();
    if (!raw) return { ok: false, err: '백업 코드나 파일 내용이 비어 있어요.' };
    var obj;
    try { obj = JSON.parse(raw); } catch (e) { return { ok: false, err: '백업 내용을 읽지 못했어요 — JSON 형식이 깨져 있어요.' }; }
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return { ok: false, err: '잔소리 스케줄러 백업 파일이 아니에요.' };
    if (obj.app !== 'jansori-scheduler') return { ok: false, err: '잔소리 스케줄러의 백업 파일이 아니에요 — 다른 앱 파일이에요.' };
    if (Number(obj.version) !== 2) return { ok: false, err: '지원하지 않는 백업 버전이에요 — 이 앱(v2.11.4)의 백업(v2)을 넣어 주세요.' };
    if (!obj.data || typeof obj.data !== 'object' || Array.isArray(obj.data)) return { ok: false, err: '백업에 저장값(data)이 없어요.' };
    var data = {}, keys = [];
    Object.keys(obj.data).forEach(function (k) {
      if (k.indexOf('hb:') !== 0) return;
      var v = obj.data[k];
      if (typeof v !== 'string') { try { v = (v != null && typeof v === 'object') ? JSON.stringify(v) : String(v == null ? '' : v); } catch (e) { v = ''; } }
      data[k] = v; keys.push(k);
    });
    if (!keys.length) return { ok: false, err: '백업에 hb:* 저장값이 하나도 없어요.' };
    return { ok: true, keys: keys, data: data, exportedAt: obj.exportedAt || '', exportedAtMs: Date.parse(obj.exportedAt || '') || 0 };
  }
  function applyBackupData(parsed) {
    if (!parsed || !parsed.ok) return { ok: false, err: (parsed && parsed.err) || '백업 내용이 올바르지 않아요.' };
    var curKeys = hbKeysInStorage(), old = collectHbStorage();
    try {
      curKeys.forEach(function (k) { localStorage.removeItem(k); });
      Object.keys(parsed.data).forEach(function (k) { localStorage.setItem(k, parsed.data[k]); });
    } catch (e) {
      // 실패하면 원래 저장값을 그대로 되돌린다(기존 데이터 100% 보존)
      try { hbKeysInStorage().forEach(function (k) { localStorage.removeItem(k); }); } catch (e2) {}
      try { Object.keys(old).forEach(function (k) { localStorage.setItem(k, old[k]); }); } catch (e3) {}
      return { ok: false, err: (e && /quota/i.test(e.name || '')) ? '저장 공간이 부족해 불러오지 못했어요. 기존 데이터는 그대로예요.' : '저장소에 쓰지 못해 불러오지 못했어요. 기존 데이터는 그대로예요.' };
    }
    Object.keys(memStore).forEach(function (k) { if (k.indexOf('hb:') === 0) delete memStore[k]; });
    try { if (window.HaruNativeAlarm && typeof window.HaruNativeAlarm.syncNow === 'function') window.HaruNativeAlarm.syncNow(true); } catch (e) {}
    try { sessionStorage.setItem('hb:restored', JSON.stringify({ keys: parsed.keys.length, at: Date.now() })); } catch (e) {}
    try { location.reload(); } catch (e) {}
    return { ok: true, keys: parsed.keys.length };
  }
  function openBackupSheet() {
    var bk = { pending: null, pasted: '', msg: '', msgType: '', err: '' };
    function fmtBackupDate(iso, ms) {
      var d = ms ? new Date(ms) : null;
      if (!d || isNaN(d.getTime())) return iso ? String(iso) : '알 수 없음';
      return d.getFullYear() + '. ' + (d.getMonth() + 1) + '. ' + d.getDate() + '. ' + (d.getHours() < 12 ? '오전' : '오후') + ' ' + ((d.getHours() % 12) || 12) + ':' + pad(d.getMinutes());
    }
    function html() {
      var count = hbKeysInStorage().length;
      var p = bk.pending;
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">📦 백업 내보내기 · 불러오기</h2>' +
        '<p class="sheet-sub">일정·세트·과목·목표·디데이·할 일·공부 통계·설정·말투 팩을 한 번에 보관하고 되돌려요.</p>' +
        '<div class="bk-block">' +
          '<div class="bk-title">📤 내보내기</div>' +
          '<div class="bk-sub">이 기기의 <b>hb:*</b> 저장값 <b id="bkKeyCount">' + count + '개</b>를 백업 코드와 .json 파일로 만들어요.</div>' +
          '<div class="bk-btns">' +
            '<button type="button" class="btn btn-primary bk-btn" id="bkCopy">📋 백업 코드 복사</button>' +
            '<button type="button" class="btn btn-soft bk-btn" id="bkDownload">💾 파일로 저장 (.json)</button>' +
          '</div>' +
          '<div class="bk-note">🎙️ 부모 목소리 녹음 음성은 기기에 따로 보관됩니다 — 백업 코드·파일에는 들어가지 않아요.</div>' +
          '<div class="bk-msg" id="bkMsg" role="status">' + esc(bk.msg) + '</div>' +
          '<div id="bkCodeFallback"></div>' +
        '</div>' +
        '<div class="bk-block">' +
          '<div class="bk-title">📥 불러오기</div>' +
          '<div class="bk-sub">내보낸 백업 코드를 붙여넣거나 .json 파일을 고르면, 확인을 거친 뒤 이 기기의 저장값을 그 백업으로 되돌려요.</div>' +
          '<label class="btn btn-soft bk-btn bk-file-btn" for="bkFile">📂 백업 파일 선택 (.json)</label>' +
          '<input type="file" id="bkFile" accept=".json,application/json" hidden>' +
          '<textarea id="bkPaste" class="f-input bk-paste" rows="3" placeholder="여기에 백업 코드(JSON)를 붙여넣으세요" aria-label="백업 코드 붙여넣기">' + esc(bk.pasted) + '</textarea>' +
          '<button type="button" class="btn btn-primary bk-btn" id="bkImportBtn">📥 불러오기</button>' +
          '<div class="bk-err" id="bkErr" role="alert">' + esc(bk.err) + '</div>' +
        '</div>' +
        (p ? '<div class="bk-confirm" id="bkConfirm" role="alert">' +
          '<b>이 백업으로 되돌릴까요?</b>' +
          '<p>백업 날짜: <b>' + esc(fmtBackupDate(p.exportedAt, p.exportedAtMs)) + '</b></p>' +
          '<p>지금 이 기기의 저장값 <b>' + count + '개</b> → 백업의 <b>' + p.keys.length + '개</b>로 덮어써요.</p>' +
          '<p class="bk-warn">지금 기기에만 있는 저장값(백업에 없는 키 포함)은 지워져요. 되돌릴 수 없으니 필요하면 먼저 내보내 두세요.</p>' +
          '<div class="bk-btns">' +
            '<button type="button" class="btn btn-ghost bk-btn" id="bkCancelImport">취소</button>' +
            '<button type="button" class="btn btn-primary bk-btn" id="bkConfirmImport">덮어쓰기 · 불러오기</button>' +
          '</div></div>' : '') +
        '<button type="button" class="btn btn-ghost btn-block bk-close" data-mclose="1">닫기</button>';
    }
    pushModal({
      id: 'backup',
      cls: 'backup-sheet',
      html: html,
      bind: function (root) {
        var msgEl = $('#bkMsg', root);
        function setMsg(t, isErr) {
          bk.msg = t || ''; bk.msgType = isErr ? 'err' : '';
          if (msgEl) { msgEl.textContent = bk.msg; msgEl.classList.toggle('err', !!isErr); }
        }
        function showFallback(json) {
          var box = $('#bkCodeFallback', root); if (!box) return;
          box.innerHTML = '<div class="bk-fallback-note">아래 코드를 길게 눌러 전체 선택 → 복사해 주세요.</div>' +
            '<textarea id="bkCodeOut" class="f-input bk-paste" rows="4" readonly aria-label="백업 코드 직접 복사용">' + esc(json) + '</textarea>';
          var ta = $('#bkCodeOut', root); if (ta) { try { ta.focus(); ta.select(); } catch (e) {} }
        }
        var bc = $('#bkCopy', root);
        if (bc) bc.addEventListener('click', function () {
          var obj = buildBackupObj(), json = JSON.stringify(obj), n = Object.keys(obj.data).length;
          function ok() { setMsg('📋 백업 코드를 복사했어요 · 저장값 ' + n + '개 · 다른 기기에서 붙여넣어 불러올 수 있어요.'); var box = $('#bkCodeFallback', root); if (box) box.innerHTML = ''; }
          function fail() { setMsg('클립보드를 쓸 수 없어 아래 코드 상자에 표시했어요 — 길게 눌러 복사해 주세요.', true); showFallback(json); }
          try {
            if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(json).then(ok).catch(fail);
            else fail();
          } catch (e) { fail(); }
        });
        var bd = $('#bkDownload', root);
        if (bd) bd.addEventListener('click', function () {
          var obj = buildBackupObj(), json = JSON.stringify(obj, null, 1);
          var d = new Date();
          var name = 'jansori-backup-' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '.json';
          try {
            var blob = new Blob([json], { type: 'application/json' });
            var url = URL.createObjectURL(blob);
            var a = document.createElement('a'); a.href = url; a.download = name; a.style.display = 'none';
            document.body.appendChild(a); a.click(); a.remove();
            setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) {} }, 2000);
            setMsg('💾 ' + name + ' 파일로 저장했어요 · 저장값 ' + Object.keys(obj.data).length + '개');
          } catch (e) { setMsg('파일로 저장하지 못했어요 — 대신 [백업 코드 복사]를 써 보세요.', true); }
        });
        var fi = $('#bkFile', root);
        if (fi) fi.addEventListener('change', function () {
          var f = fi.files && fi.files[0]; if (!f) return;
          if (f.size > 5 * 1024 * 1024) { bk.err = '파일이 너무 커요 (5MB 이하 .json 파일)'; bk.pending = null; refreshModal(); return; }
          var rdr = new FileReader();
          rdr.onload = function () {
            var txt = String(rdr.result || '');
            bk.pasted = txt; bk.err = '';
            var p = parseBackupText(txt);
            if (!p.ok) { bk.pending = null; bk.err = p.err; refreshModal(); return; }
            bk.pending = p; refreshModal();
          };
          rdr.onerror = function () { bk.err = '파일을 읽지 못했어요.'; bk.pending = null; refreshModal(); };
          try { rdr.readAsText(f); } catch (e) { bk.err = '파일을 읽지 못했어요.'; refreshModal(); }
        });
        var paste = $('#bkPaste', root);
        if (paste) paste.addEventListener('input', function () { bk.pasted = paste.value; });
        var ib = $('#bkImportBtn', root);
        if (ib) ib.addEventListener('click', function () {
          var txt = paste ? paste.value : bk.pasted;
          bk.pasted = txt;
          var p = parseBackupText(txt);
          if (!p.ok) { bk.pending = null; bk.err = p.err; refreshModal(); return; }
          bk.err = ''; bk.pending = p; refreshModal();
        });
        var ci = $('#bkCancelImport', root);
        if (ci) ci.addEventListener('click', function () { bk.pending = null; bk.err = ''; refreshModal(); });
        var cf = $('#bkConfirmImport', root);
        if (cf) cf.addEventListener('click', function () {
          var p = bk.pending; if (!p) return;
          var rr = applyBackupData(p);
          if (!rr.ok) { bk.err = rr.err; bk.pending = null; refreshModal(); }
        });
        // 확인 단계가 열리면 바로 보이도록 시트를 내려 준다
        if ($('#bkConfirm', root)) { try { $('#bkConfirm', root).scrollIntoView({ block: 'nearest' }); } catch (e) {} }
      }
    });
  }

  /* ---------- 보호자 곱셈 잠금 게이트 ---------- */
  function guardianUnlocked() {
    var until = sget('hb:unlockedUntil', 0);
    return until && until > Date.now();
  }
  function requireGuardian(reason, cb) {
    if (guardianUnlocked()) { cb(); return; }
    openGate(reason, cb);
  }
  function openGate(reason, cb) {
    var a = 3 + Math.floor(Math.random() * 7), b = 3 + Math.floor(Math.random() * 7);
    var ans = '', wrong = 0, err = '';
    var refs = null;  // v13.3: 키패드 클릭마다 모달을 다시 그리지 않고 정답 칸·안내만 제자리 갱신
    function render() {
      return '<div class="gate-box">' +
        '<div class="gate-emoji">🔒</div>' +
        '<h2 class="sheet-title" style="text-align:center">보호자 확인</h2>' +
        '<p class="gate-reason">' + esc(reason || '보호자만 바꿀 수 있는 설정이에요') + '</p>' +
        '<div class="gate-q"><span class="gate-expr">' + a + ' × ' + b + ' =</span><span class="gate-answer' + (ans ? ' filled' : '') + '">' + (ans || '?') + '</span></div>' +
        '<div class="gate-err">' + esc(err) + '</div>' +
        '<div class="keypad">' + [1, 2, 3, 4, 5, 6, 7, 8, 9].map(function (n) { return '<button class="gate-key" data-k="' + n + '">' + n + '</button>'; }).join('') +
          '<button class="gate-key gate-fn" data-k="del">←</button><button class="gate-key" data-k="0">0</button><button class="gate-key gate-fn gate-ok" data-k="ok">확인</button></div>' +
        '<button class="btn btn-ghost btn-block" id="gateCancel" style="margin-top:10px">취소</button>' +
        '</div>';
    }
    function sync() {
      if (!refs) return;
      if (refs.ans) { refs.ans.textContent = ans || '?'; refs.ans.classList.toggle('filled', !!ans); }
      if (refs.err) refs.err.textContent = err;
      if (refs.expr) refs.expr.textContent = a + ' × ' + b + ' =';
    }
    function press(k) {
      if (k === 'del') { ans = ans.slice(0, -1); err = ''; sync(); return; }
      if (k === 'ok') {
        if (ans === '') return;
        if (+ans === a * b) {
          sset('hb:unlockedUntil', Date.now() + 20 * 60 * 1000);
          popModal();
          toast('보호자 잠금 해제 ✓', null, null, 2200);
          if (cb) { try { cb(); } catch (e) {} }
          if (S.tab === 'nag') renderNag();
          return;
        }
        wrong++; err = '앗, 다시 계산해 볼까요?'; ans = '';
        if (wrong >= 2) { a = 3 + Math.floor(Math.random() * 7); b = 3 + Math.floor(Math.random() * 7); wrong = 0; }
        sync();
        return;
      }
      if (/^[0-9]$/.test(k)) { if (ans.length < 3) { ans += k; err = ''; } sync(); }
    }
    var onKey = null;
    pushModal({
      id: 'gate',
      cls: 'center gate-sheet',
      html: render,
      bind: function (root) {
        refs = { ans: $('.gate-answer', root), err: $('.gate-err', root), expr: $('.gate-expr', root) };
        $$('.gate-key', root).forEach(function (btn) { btn.addEventListener('click', function () { press(btn.dataset.k); }); });
        var c = $('#gateCancel', root); if (c) c.addEventListener('click', function () { popModal(); });
        if (onKey) document.removeEventListener('keydown', onKey);
        onKey = function (ev) {
          if (!isModalOpen('gate')) { document.removeEventListener('keydown', onKey); onKey = null; return; }
          if (/^[0-9]$/.test(ev.key)) press(ev.key);
          else if (ev.key === 'Backspace') press('del');
          else if (ev.key === 'Enter') press('ok');
        };
        document.addEventListener('keydown', onKey);
      },
      onClose: function () { refs = null; if (onKey) { document.removeEventListener('keydown', onKey); onKey = null; } }
    });
  }

  /* ══════════════════════════ 소리 · TTS ══════════════════════════ */
  var audioCtx = null;
  function ensureAudio() {
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === 'suspended') audioCtx.resume();
      return audioCtx;
    } catch (e) { return null; }
  }
  function beep(times) {
    var ctx = ensureAudio(); if (!ctx) return;
    try {
      var t0 = ctx.currentTime;
      for (var i = 0; i < (times || 1); i++) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.type = 'sine'; o.frequency.value = 880;
        g.gain.setValueAtTime(0.0001, t0 + i * 0.28);
        g.gain.exponentialRampToValueAtTime(0.22, t0 + i * 0.28 + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, t0 + i * 0.28 + 0.22);
        o.connect(g); g.connect(ctx.destination);
        o.start(t0 + i * 0.28); o.stop(t0 + i * 0.28 + 0.24);
      }
    } catch (e) {}
  }
  var userGestured = false;
  function vibrate(p) { if (!userGestured) return; try { if (navigator.vibrate) navigator.vibrate(p); } catch (e) {} }

  var speakingBtn = null, speakTimer = 0, curAudio = null;
  /* v13: 네이티브(Android APK) TTS 브리지 — Capacitor HaruAlarm.speak / stopSpeak.
     일반 브라우저(PWA)에는 Capacitor 가 없으므로 기존 speechSynthesis 경로를 그대로 쓴다. */
  function nativeTtsPlugin() {
    try {
      var C = window.Capacitor;
      if (!(C && typeof C.isNativePlatform === 'function' && C.isNativePlatform())) return null;
      var p = (C.Plugins && C.Plugins.HaruAlarm) || (window.HaruNativeAlarm && window.HaruNativeAlarm.plugin) || null;
      return (p && typeof p.speak === 'function') ? p : null;
    } catch (e) { return null; }
  }
  var nativeTtsListenerBound = null;
  function bindNativeTtsEnd(p) {
    if (!p || nativeTtsListenerBound === p) return;
    nativeTtsListenerBound = p;
    try {
      if (typeof p.addListener === 'function') {
        p.addListener('ttsEnd', function (ev) {
          if (speakingBtn) { try { clearSpeakBtn(); } catch (e) {} }
          window.__hbSpeaking = false;
          try { window.__hbLastSpoken.endedAt = Date.now(); if (ev && ev.utteranceId) window.__hbLastSpoken.endedUtterance = ev.utteranceId; } catch (e2) {}
        });
      }
    } catch (e) {}
  }
  function stopNativeTts() {
    try { var np = nativeTtsPlugin(); if (np && typeof np.stopSpeak === 'function') np.stopSpeak(); } catch (e) {}
  }
  function stopAudio() {
    try { if (curAudio && curAudio.au) { curAudio.au.pause(); } } catch (e) {}
    curAudio = null;
    stopNativeTts();
  }
  function pickKoVoice() {
    try {
      var vs = window.speechSynthesis.getVoices() || [];
      for (var i = 0; i < vs.length; i++) if (/^ko/i.test(vs[i].lang)) return vs[i];
    } catch (e) {}
    return null;
  }
  /* v11: 말투 id → 목소리 설정. 'pack:<id>' 면 팩의 언어·높낮이·속도·audioUrl, 아니면 기본 4말투 */
  function voiceConfig(toneId) {
    var pid = packIdOfVoice(toneId);
    if (pid && VP) {
      var p = VP.get(pid);
      if (p) return { id: toneId, packId: pid, lang: p.lang || 'ko-KR', pitch: p.pitch, rate: p.rate, gender: p.gender || '',
        audioUrl: p.audioUrl || null, voiceTag: p.voiceTag || '', ttsHint: p.ttsHint || '' };
    }
    var cvid = customVoiceIdOfTone(toneId);
    if (cvid) return { id: toneId, packId: null, customId: cvid, lang: 'ko-KR', pitch: 1.0, rate: 1.0, gender: '', audioUrl: null, voiceTag: '', ttsHint: '' };
    var t = TONE_MAP[toneId] || TONES[0];
    return { id: t.id, packId: null, lang: 'ko-KR', pitch: t.pitch, rate: t.rate, gender: '', audioUrl: null, voiceTag: '', ttsHint: '' };
  }
  /* v11: 기기 음성 목록에서 언어(BCP-47)가 맞는 목소리를 고른다. 없으면 null → lang 만 지정하고 부드럽게 진행 */
  function pickVoiceFor(lang, gender) {
    try {
      var vs = window.speechSynthesis.getVoices() || [];
      if (!vs.length) return null;
      var want = String(lang || 'ko-KR').toLowerCase().replace('_', '-');
      var base = want.split('-')[0];
      var exact = [], loose = [];
      for (var i = 0; i < vs.length; i++) {
        var vl = String(vs[i].lang || '').toLowerCase().replace('_', '-');
        if (vl === want) exact.push(vs[i]);
        else if (vl.indexOf(base) === 0) loose.push(vs[i]);
      }
      var cands = exact.length ? exact : loose;
      if (!cands.length) return null;
      if (gender) {
        var rx = gender === 'f'
          ? /(female|woman|여성|girl|samantha|zira|susan|karen|moira|tessa|yuna|kyoko|nanami|ting|mei|paulina|monica|amelie|denise|anna|katya|elena|alice|linda|hoai|thu)/i
          : /(male|man|남성|boy|daniel|david|alex|fred|otoya|keita|yunjun|kangkang|yunjian|jorge|diego|thomas|bernd|stefan|yuri|dmitri|paolo|luca|minh)/i;
        for (var j = 0; j < cands.length; j++) if (rx.test(String(cands[j].name || ''))) return cands[j];
      }
      return cands[0];
    } catch (e) { return null; }
  }
  try {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.getVoices();
      window.speechSynthesis.onvoiceschanged = function () { try { window.speechSynthesis.getVoices(); } catch (e) {} };
    }
  } catch (e) {}
  function clearSpeakBtn() {
    if (speakingBtn) {
      try { speakingBtn.btn.innerHTML = speakingBtn.html; speakingBtn.btn.classList.remove('speaking'); } catch (e) {}
      speakingBtn = null;
    }
  }
  function speak(text, toneId, btn) {
    text = String(text || '');
    var vc = voiceConfig(toneId) || {};
    window.__hbLastSpoken = { text: text, tone: toneId, btn: btn ? (btn.dataset.stage || btn.id || '') : '', at: Date.now(), lang: vc.lang || 'ko-KR', packId: vc.packId || null, voiceTag: vc.voiceTag || '', via: 'tts' };
    // v11: audioUrl 훅 — 팩에 MP3 주소가 들어 있으면 TTS보다 먼저 MP3를 재생한다(실패하면 TTS로 폴백)
    if (vc.audioUrl) {
      try {
        stopAudio(); clearSpeakBtn();
        var au = new Audio(vc.audioUrl); curAudio = { au: au, url: '' };
        window.__hbLastSpoken.via = 'mp3';
        if (btn) { speakingBtn = { btn: btn, html: btn.innerHTML }; btn.classList.add('speaking'); }
        var onEnd = function () { if (speakingBtn && speakingBtn.btn === btn) clearSpeakBtn(); window.__hbSpeaking = false; if (curAudio && curAudio.au === au) curAudio = null; };
        au.onended = onEnd;
        var ap = au.play();
        if (ap && ap.catch) ap.catch(function () { window.__hbLastSpoken.via = 'tts-fallback'; speakTTS(text, toneId, btn, vc); });
        window.__hbSpeaking = true;
        return true;
      } catch (e) { window.__hbLastSpoken.via = 'tts-fallback'; }
    }
    return speakTTS(text, toneId, btn, vc);
  }
  function speakTTS(text, toneId, btn, vc) {
    vc = vc || voiceConfig(toneId) || {};
    // v13: 네이티브 APK(Android WebView)에서는 HaruAlarm.speak 로 기기 TTS를 직접 부른다
    var np = nativeTtsPlugin();
    if (np) return nativeSpeakTTS(np, text, toneId, btn, vc);
    if (!('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
      toast('이 기기에서는 TTS 음성을 지원하지 않아요', null, null, 2600);
      return false;
    }
    try {
      window.speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = vc.lang || 'ko-KR';
      u.pitch = vc.pitch; u.rate = vc.rate; u.volume = 1;
      var pv = vc.packId ? pickVoiceFor(vc.lang, vc.gender) : pickKoVoice();
      if (pv) { u.voice = pv; try { window.__hbLastSpoken.voiceName = pv.name || ''; } catch (e) {} }
      try { window.__hbLastSpoken.lang = u.lang; window.__hbLastSpoken.via = 'tts'; } catch (e) {}
      clearSpeakBtn();
      if (btn) { speakingBtn = { btn: btn, html: btn.innerHTML }; btn.classList.add('speaking'); }
      var fin = function () { if (speakingBtn && speakingBtn.btn === btn) clearSpeakBtn(); window.__hbSpeaking = false; };
      u.onend = fin; u.onerror = fin;
      window.__hbSpeaking = true;
      window.speechSynthesis.speak(u);
      var est = Math.min(22000, 1600 + text.length * 95);
      clearTimeout(speakTimer); speakTimer = setTimeout(fin, est);
      return true;
    } catch (e) { toast('음성을 읽지 못했어요', null, null, 2400); return false; }
  }
  /* v13: 네이티브 TTS 경로 — HaruAlarm.speak({text, lang, rate, pitch, flush:true}) · ttsEnd 리스너 1회 등록 */
  function nativeSpeakTTS(np, text, toneId, btn, vc) {
    bindNativeTtsEnd(np);
    var lang = vc.lang || 'ko-KR';
    var rate = (typeof vc.rate === 'number' && isFinite(vc.rate)) ? vc.rate : 1.0;
    var pitch = (typeof vc.pitch === 'number' && isFinite(vc.pitch)) ? vc.pitch : 1.0;
    var fallbackId = 'tts-' + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36);
    try {
      window.__hbLastSpoken.via = 'native-tts';
      window.__hbLastSpoken.lang = lang;
      window.__hbLastSpoken.nativeLangFallback = false;
      window.__hbLastSpoken.utteranceId = fallbackId;
    } catch (e) {}
    clearSpeakBtn();
    if (btn) { speakingBtn = { btn: btn, html: btn.innerHTML }; try { btn.classList.add('speaking'); } catch (e2) {} }
    window.__hbSpeaking = true;
    function fail() {
      try { window.__hbLastSpoken.via = 'native-tts-fail'; } catch (e) {}
      clearSpeakBtn(); window.__hbSpeaking = false;
      toast('음성을 읽지 못했어요', null, null, 2400);
      return false;
    }
    function recordResult(r) {
      try {
        if (r && typeof r === 'object') {
          window.__hbLastSpoken.nativeLangFallback = !!(r.langFallback || r.fallback || r.langFallbackUsed);
          if (r.utteranceId) window.__hbLastSpoken.utteranceId = r.utteranceId;
          if (r.lang) window.__hbLastSpoken.lang = r.lang;
        }
      } catch (e) {}
    }
    try {
      // 기존 speechSynthesis.cancel() 자리: 네이티브에서도 이전 발음을 먼저 멈춘다
      if (typeof np.stopSpeak === 'function') { try { np.stopSpeak(); } catch (e3) {} }
      var res = np.speak({ text: text, lang: lang, rate: rate, pitch: pitch, flush: true });
      if (res && typeof res.then === 'function') {
        res.then(function (r) {
          if (r && r.ok === false) { fail(); return; }
          recordResult(r);
        }).catch(function () { fail(); });
      } else if (res && typeof res === 'object' && res.ok === false) {
        return fail();
      } else {
        recordResult(res);
      }
      clearTimeout(speakTimer);
      var est = Math.min(22000, 1600 + text.length * 95);
      speakTimer = setTimeout(function () { if (speakingBtn && speakingBtn.btn === btn) clearSpeakBtn(); window.__hbSpeaking = false; }, est);
      return true;
    } catch (e) { return fail(); }
  }

  /* ══════════════════════════ 타이머 ══════════════════════════ */
  function pickDefaultBlock(sched, nm) {
    if (!sched.length) return null;
    nm = (nm == null) ? nowMins() : nm;
    var i = activeIndex(sched, nm);
    if (i >= 0) {
      var b = sched[i];
      // 자정을 넘긴 취침 블록의 새벽 시간대에는 자는 블록 대신 다음에 시작할 블록을 고른다
      if (blockEnd(b) > 1440 && nm < blockEnd(b) - 1440) {
        for (var k = i + 1; k < sched.length; k++) if (sched[k].start > nm) return sched[k];
        return sched[0];
      }
      return b;
    }
    for (var k2 = 0; k2 < sched.length; k2++) if (sched[k2].start > nm) return sched[k2];
    return sched[0];
  }
  // HB-04: 타이머는 ‘일정 기본 길이(base)’와 ‘사용자가 ＋5분으로 더한 시간(extra)’을 나눠 저장한다.
  //  · 일정 길이가 바뀌면 기본 길이 차이만 반영하고 더한 시간은 그대로 남긴다
  //  · 시작 전에 누른 ＋5분도 그대로 남아 시작·새로고침·재개 뒤에도 유지된다
  function timerBaseOf(t, b) {
    var base = Math.max(1, Math.round(b.dur * 60));
    var extra = Math.round(t.extra || 0);
    if (t.base == null) extra = Math.max(0, Math.round((t.total || base) - base));  // 예전 저장값 이전
    return { base: base, extra: extra };
  }
  function newTimerOf(block) {
    var base = Math.max(1, Math.round(block.dur * 60));
    return { mode: S.mode, blockId: block.id, base: base, extra: 0, total: base, remaining: base, endAt: 0, running: false };
  }
  function computeManualTimer() {
    var sched = getSched(S.mode); if (!sched.length) return null;
    var t = getTimer();
    if (t && t.mode === S.mode) {
      var b = null; for (var i = 0; i < sched.length; i++) if (sched[i].id === t.blockId) b = sched[i];
      if (b) {
        var bx = timerBaseOf(t, b);
        var baseChanged = false;
        if (t.base != null && t.base !== bx.base) {
          var delta = bx.base - t.base;
          if (t.running) t.endAt += delta * 1000; else t.remaining = Math.max(0, (t.remaining || 0) + delta);
          baseChanged = true;
        }
        t.base = bx.base; t.extra = bx.extra; t.total = Math.max(1, bx.base + bx.extra);
        if (!t.running && t.remaining > t.total) t.remaining = t.total;
        if (baseChanged) saveTimer(t);
        return { t: t, block: b };
      }
    }
    var nm = nowMins();
    var ai = activeIndex(sched, nm);
    var b2 = ai >= 0 ? sched[ai] : pickDefaultBlock(sched, nm);
    return { t: newTimerOf(b2), block: b2, ephemeral: true };
  }
  /* ---------- v12: 타이머 두 가지 기준 ----------
     'real'(원래 시간 · 기본): 남은 시간 = 실제 블록 종료 시각 − 지금, 진행률 = 경과 / 전체 길이.
        아무것도 안 눌러도 실제 시계와 1초 단위로 같이 줄고, 블록이 바뀌면 자동으로 새 블록을 따라간다.
     'manual'(내 타이머): 일시정지·＋5분·처음부터 다시·블록 선택으로 사용자가 보정한 타이머.
        두 값은 따로 저장되어 토글로 언제든 비교할 수 있다. */
  function timerMode() { return UI.timerMode === 'manual' ? 'manual' : 'real'; }
  function setTimerMode(m) {
    m = m === 'manual' ? 'manual' : 'real';
    if (UI.timerMode === m) return;
    UI.timerMode = m;
    store.set(K.ui, UI);
  }
  function realRemainSecOf(b, nowS) {
    var endS = (blockEnd(b) % 1440) * 60;
    if (endS === nowS) return 0;
    return endS > nowS ? (endS - nowS) : (endS + 86400 - nowS);
  }
  function realRemainForBlock(block) {
    var now = new Date();
    if (!coversNow(block, nowMins(now))) return null;
    var totalSec = Math.max(1, Math.round(block.dur * 60));
    return clamp(realRemainSecOf(block, nowSecs(now)), 0, totalSec);
  }
  function timerView() {
    var sched = getSched(S.mode); if (!sched.length) return null;
    var vm = timerMode();
    if (vm === 'manual') {
      var ct = computeManualTimer(); if (!ct) return null;
      var t = ct.t, total = Math.max(1, t.total), rem = timerRemainSec(t);
      return { mode: 'manual', block: ct.block, t: t, total: total, remain: rem, frac: clamp(rem / total, 0, 1),
        running: !!t.running, idle: !t.running && rem >= total - 0.5, paused: !t.running && rem > 0.5 && rem < total - 0.5, ended: rem <= 0.5,
        active: false, virtual: !!ct.ephemeral };
    }
    var now = new Date(), nm = nowMins(now), nowS = nowSecs(now);
    var idx = activeIndex(sched, nm);
    if (idx >= 0) {
      var b = sched[idx], totalR = Math.max(1, Math.round(b.dur * 60));
      var remR = clamp(realRemainSecOf(b, nowS), 0, totalR);
      return { mode: 'real', block: b,
        t: { mode: S.mode, blockId: b.id, base: totalR, extra: 0, total: totalR, remaining: remR, endAt: Date.now() + remR * 1000, running: remR > 0, virtual: true, real: true },
        total: totalR, remain: remR, frac: clamp(remR / totalR, 0, 1), running: remR > 0, idle: false, paused: false, ended: remR <= 0, active: true, virtual: true };
    }
    var b2 = pickDefaultBlock(sched, nm), tot2 = Math.max(1, Math.round(b2.dur * 60));
    return { mode: 'real', block: b2,
      t: { mode: S.mode, blockId: b2.id, base: tot2, extra: 0, total: tot2, remaining: tot2, endAt: 0, running: false, virtual: true, real: true },
      total: tot2, remain: tot2, frac: 1, running: false, idle: true, paused: false, ended: false, active: false, virtual: true };
  }
  // 공개 API: 지금 선택된 기준(원래 시간/내 타이머)의 타이머를 돌려준다
  function computeTimer() {
    var v = timerView(); if (!v) return null;
    return { t: v.t, block: v.block, viewMode: v.mode, view: v };
  }
  function timerRemainSec(t) { return t.running ? Math.max(0, (t.endAt - Date.now()) / 1000) : Math.max(0, t.remaining); }
  function timerCmd(cmd, blockId) {
    var sched = getSched(S.mode); if (!sched.length) return null;
    var vm = timerMode();
    var block = null;
    if (blockId) { for (var i = 0; i < sched.length; i++) if (sched[i].id === blockId) block = sched[i]; }
    var base = 0, t, realLive = false;
    if (vm === 'manual') {
      var cur = computeManualTimer();
      if (!block) block = cur ? cur.block : null;
      if (!block) return null;
      base = Math.max(1, Math.round(block.dur * 60));
      t = Object.assign({}, cur.t);
      if (t.blockId !== block.id) t = newTimerOf(block);
      if (t.base == null) { t.base = base; t.extra = Math.max(0, Math.round((t.total || base) - base)); }
    } else {
      if (!block) { var v0 = timerView(); block = v0 ? v0.block : null; }
      if (!block) return null;
      base = Math.max(1, Math.round(block.dur * 60));
      var rr = realRemainForBlock(block);
      realLive = rr != null && rr > 0.5;
      // 원래 시간 상태에서 조작하면, 지금 실제 남은 시간을 출발점으로 내 타이머가 된다
      t = { mode: S.mode, blockId: block.id, base: base, extra: 0, total: base, remaining: rr != null ? rr : base, endAt: 0, running: false };
    }
    if (cmd === 'start' || cmd === 'toggle') {
      if (t.running) { t.remaining = timerRemainSec(t); t.running = false; t.endAt = 0; }
      else {
        if (t.remaining <= 0.5) { t.base = base; t.extra = 0; t.total = base; t.remaining = base; }
        t.endAt = Date.now() + t.remaining * 1000; t.running = true; ensureAudio();
      }
      saveTimer(t); setTimerMode('manual');
    } else if (cmd === 'pause') {
      if (t.running) { t.remaining = timerRemainSec(t); t.endAt = 0; }
      t.running = false;
      saveTimer(t); setTimerMode('manual');
    } else if (cmd === 'plus5') {
      t.extra = Math.round(t.extra || 0) + 300;
      t.total = t.base + t.extra;
      if (t.running) t.endAt += 300000;
      else {
        t.remaining += 300;
        // 원래 시간(실제 시계로 진행 중)에서 ＋5분을 눌렀으면 멈추지 않고 그대로 이어서 흐른다
        if (realLive) { t.running = true; t.endAt = Date.now() + t.remaining * 1000; }
      }
      saveTimer(t); setTimerMode('manual'); ensureAudio();
    } else if (cmd === 'reset') {
      t.base = base; t.extra = 0; t.total = base; t.remaining = base; t.running = false; t.endAt = 0;
      saveTimer(t); setTimerMode('manual');
    } else if (cmd === 'select') {
      t = newTimerOf(block); saveTimer(t); setTimerMode('manual');
    }
    return { t: t, block: block };
  }
  function checkTimerDone() {
    var t = getTimer(); if (!t || !t.running || t.mode !== S.mode) return;
    if (t.endAt - Date.now() <= 0) {
      var sched = getSched(S.mode), b = null;
      for (var i = 0; i < sched.length; i++) if (sched[i].id === t.blockId) b = sched[i];
      t.running = false; t.endAt = 0; t.remaining = 0; saveTimer(t);
      onTimerFinished(b);
    }
  }
  function onTimerFinished(b) {
    if (!b) return;
    if (acPaused()) {  // v13.4: 쉬는 날 — 진행 알림 소리·배너 정지
      if (S.tab === 'timer' || S.tab === 'stand') renderTab();
      var tp0 = modalStack[modalStack.length - 1];
      if (tp0 && tp0.id === 'timerpop') refreshModal();
      updateTopTimer();
      return;
    }
    var silent = acMuted();  // v13.4: 알람 소리만 끔 — 배너만 조용히 표시
    var tone = activeTone(), toneId = tone.id;
    var line = (tone.isPack || tone.isCustom) ? getPhrase(toneId, catForBlock(b), 'done', b.title) : (FINISH_LINES[toneId] || FINISH_LINES.coach);
    if (!silent) { ensureAudio(); beep(3); vibrate([180, 90, 180]); speak(line, toneId, null); }
    showAlarmBanner({ emoji: (tone.isPack || tone.isCustom) ? tone.emoji : '⏰', kicker: ((tone.isPack || tone.isCustom) ? tone.name + ' · ' : '') + '타이머 종료 · ' + b.title, text: line, badge: (silent ? '🔇 소리 끔 · ' : '') + (tone.isPack ? ('🎭 52종 팩 · ' + (tone.voiceChip || '')) : (tone.isCustom ? '🎙 내 목소리' : '')) });
    if (S.tab === 'timer' || S.tab === 'stand') renderTab();
    var top = modalStack[modalStack.length - 1];
    if (top && top.id === 'timerpop') refreshModal();
    updateTopTimer();
  }
  function finishTimerAfterDone(b) {
    var t = getTimer();
    if (t && t.mode === S.mode && t.blockId === b.id) saveTimer(null);
    var sched = getSched(S.mode), idx = -1;
    for (var i = 0; i < sched.length; i++) if (sched[i].id === b.id) idx = i;
    if (idx >= 0 && sched.length > 1) {
      var nx = nextOf(sched, idx, nowMins());
      if (nx && nx.block.id === b.id) nx = null;
      if (nx) saveTimer(newTimerOf(nx.block));
    }
    if (S.tab === 'timer') renderTimer();
    var top = modalStack[modalStack.length - 1];
    if (top && top.id === 'timerpop') refreshModal();
    updateTopTimer();
  }
  function openTimerForCurrent() {
    var sched = getSched(S.mode); if (!sched.length) { switchTab('timer'); return; }
    if (timerMode() === 'real') { openTimerPopup(); return; }
    var b = pickDefaultBlock(sched);
    var ct = computeTimer();
    if (ct && ct.block.id !== b.id && !ct.t.running) timerCmd('select', b.id);
    openTimerPopup();
  }
  function ttWedgePath(f) {
    var cx = 120, cy = 120, r = 104;
    if (f >= 0.9995) return 'M 120 16 A 104 104 0 1 1 119.99 16 Z';
    if (f <= 0.0005) return 'M 120 120 L 120 16 Z';
    var ang = f * Math.PI * 2;
    var x = cx + r * Math.sin(ang), y = cy - r * Math.cos(ang);
    var large = ang > Math.PI ? 1 : 0;
    return 'M ' + cx + ' ' + cy + ' L ' + cx + ' ' + (cy - r) + ' A ' + r + ' ' + r + ' 0 ' + large + ' 1 ' + x.toFixed(2) + ' ' + y.toFixed(2) + ' Z';
  }
  function tickMarks() {
    var s = '';
    for (var i = 0; i < 12; i++) {
      var a = i * Math.PI / 6, r1 = 111, r2 = 117;
      s += '<line x1="' + (120 + r1 * Math.sin(a)).toFixed(1) + '" y1="' + (120 - r1 * Math.cos(a)).toFixed(1) + '" x2="' + (120 + r2 * Math.sin(a)).toFixed(1) + '" y2="' + (120 - r2 * Math.cos(a)).toFixed(1) + '"/>';
    }
    return s;
  }
  function timerStateText(v) {
    if (!v) return '';
    if (v.mode === 'real') {
      if (v.active) return v.ended ? '시간 종료!' : '집중하는 중…';
      return '준비됐어요';
    }
    return v.running ? '집중하는 중…' : (v.ended ? '시간 종료!' : (v.idle ? '준비됐어요' : '일시정지됨'));
  }
  function timerMainIsRunning(v) {
    return !!v && ((v.mode === 'real' && v.active && !v.ended) || (v.mode === 'manual' && v.running));
  }
  function timerMainBtnLabel(v) { return timerMainIsRunning(v) ? '일시정지' : '시작'; }
  // v13.4: OS 이모지(⏸ ▶) 대신 currentColor 커스텀 SVG — 어떤 안드로이드 폰에서도 선명
  function timerMainBtnHTML(v) {
    return timerMainIsRunning(v) ? uiIco('pauseBars', 'ti-svg') + '<span>일시정지</span>' : uiIco('play', 'ti-svg') + '<span>시작</span>';
  }
  function timerHintText(v) {
    if (!v) return '';
    if (v.mode === 'real') {
      return v.active ? '실제 시계와 1초 단위로 같아요 — 아무것도 안 눌러도 줄어들어요' : '아직 블록 전이에요 — 실제 시각이 되면 자동으로 시작돼요';
    }
    return '내가 조작한 보정 타이머 — 원래 시간과 따로 유지돼요';
  }
  function timerWidgetHTML(ct) {
    var v = timerView();
    if (!v) return '';
    var sched = getSched(S.mode);
    var b = v.block, tg = tagOf(b.tag);
    var f = v.frac, rem = v.remain;
    return '<div class="timer-wrap" data-block-id="' + esc(b.id) + '" data-tmode="' + v.mode + '">' +
      '<div class="tm-modebar">' +
        '<div class="tm-toggle" id="timerModeSeg" role="tablist" aria-label="타이머 기준 선택">' +
          '<button type="button" role="tab" class="tm-seg' + (v.mode === 'real' ? ' active' : '') + '" data-tmode="real" aria-selected="' + (v.mode === 'real') + '">' + uiIco('clock', 'tm-seg-ico') + '<span>원래 시간</span></button>' +
          '<button type="button" role="tab" class="tm-seg' + (v.mode === 'manual' ? ' active' : '') + '" data-tmode="manual" aria-selected="' + (v.mode === 'manual') + '">' + uiIco('sliders', 'tm-seg-ico') + '<span>내 타이머</span></button>' +
        '</div>' +
        '<div class="tm-hint" id="timerHint">' + timerHintText(v) + '</div>' +
      '</div>' +
      '<div class="pick-row" id="pickRow" aria-label="타이머로 할 블록 고르기">' + sched.map(function (x) {
        var g = tagOf(x.tag);
        return '<button class="pick-chip' + (x.id === b.id ? ' active' : '') + '" data-pick="' + esc(x.id) + '"><i style="background:' + g.color + '"></i>' + esc(x.title) + '</button>';
      }).join('') + '</div>' +
      '<div class="timer-card" style="--tc:' + tg.color + '">' +
        '<div class="timer-topline"><span class="chip tag-chip" style="--tc:' + tg.color + '">' + tg.emoji + ' ' + esc(b.tag) + '</span>' +
          '<span class="tm-badge" id="timerBadge"' + (v.mode === 'manual' ? '' : ' hidden') + '>' + uiIco('sliders', 'tm-badge-ico') + '보정</span></div>' +
        '<h2 class="timer-title">' + esc(b.title) + '</h2>' +
        '<div class="timer-sub">' + fmtHM(b.start) + ' – ' + fmtEnd(blockEnd(b)) + (blockEnd(b) >= 1440 ? ' (다음 날)' : '') + ' · ' + fmtDur(b.dur) + '</div>' +
        '<div class="tt" id="ttBox">' +
          '<svg viewBox="0 0 240 240" aria-hidden="true">' +
            '<circle class="tt-track" cx="120" cy="120" r="104"/>' +
            '<path class="tt-wedge" id="ttWedge" d="' + ttWedgePath(f) + '"/>' +
            '<g class="tt-ticks">' + tickMarks() + '</g>' +
            '<circle class="tt-inner" cx="120" cy="120" r="82"/>' +
            '<circle class="tt-rim" cx="120" cy="120" r="104" fill="none"/>' +
          '</svg>' +
          '<div class="tt-center"><div class="tt-time' + (fmtLeft(rem).length > 5 ? ' long' : '') + '" id="timerTime">' + fmtLeft(rem) + '</div><div class="tt-label" id="timerState">' + timerStateText(v) + '</div></div>' +
        '</div>' +
        '<div class="timer-ctrl">' +
          '<button class="btn btn-ghost t-ic" id="timerReset" aria-label="처음부터 다시">' + uiIco('reset', 'ti-svg') + '</button>' +
          '<button class="btn btn-primary btn-big" id="timerStart">' + timerMainBtnHTML(v) + '</button>' +
          '<button class="btn btn-soft btn-big" id="timerPlus">' + uiIco('plus', 'ti-svg') + '<span>5분</span></button>' +
        '</div>' +
        '<button class="btn btn-done btn-block" id="timerDone">' + uiIco('check', 'ti-svg') + '<span>완료 체크하고 별점 남기기</span></button>' +
      '</div>' +
      '<div class="card next-guide" id="nextGuide" role="button" tabindex="0"></div>' +
    '</div>';
  }
  function timerMainCmd(v) {
    if (!v) return '';
    if (v.mode === 'real') return (v.active && !v.ended) ? 'pause' : 'start';
    return v.running ? 'pause' : 'start';
  }
  function bindTimerWidget(root) {
    root = root || document;
    var sched = getSched(S.mode);
    $$('.tm-seg', root).forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (timerMode() === btn.dataset.tmode) return;
        setTimerMode(btn.dataset.tmode);
        refreshTimerViews();
        toast(btn.dataset.tmode === 'manual' ? '✋ 내 타이머로 봐요 — 보정한 시간 기준' : '🕒 원래 시간으로 봐요 — 실제 시계 기준', null, null, 1800);
      });
    });
    $$('.pick-chip', root).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var ct = computeTimer(); if (!ct || btn.dataset.pick === ct.block.id) return;
        var nb = null; sched.forEach(function (x) { if (x.id === btn.dataset.pick) nb = x; });
        timerCmd('select', btn.dataset.pick);
        refreshTimerViews();
        if (nb) toast('타이머를 옮겼어요 · ' + nb.title, null, null, 1800);
      });
    });
    var sb = root.querySelector('#timerStart');
    if (sb) sb.addEventListener('click', function () {
      var v = timerView(); if (!v) return;
      timerCmd(timerMainCmd(v), v.block.id); refreshTimerViews();
    });
    var pl = root.querySelector('#timerPlus');
    if (pl) pl.addEventListener('click', function () { var v = timerView(); if (!v) return; timerCmd('plus5', v.block.id); refreshTimerViews(); toast('＋5분! 시간을 늘렸어요', null, null, 1800); });
    var rs = root.querySelector('#timerReset');
    if (rs) rs.addEventListener('click', function () { var v = timerView(); if (!v) return; timerCmd('reset', v.block.id); refreshTimerViews(); toast('타이머를 처음부터 다시 시작해요', null, null, 1800); });
    var dn = root.querySelector('#timerDone');
    if (dn) dn.addEventListener('click', function () {
      var v = timerView(); if (!v) return;
      var b = v.block, log = getLog(S.mode);
      if (!log[b.id]) {
        log[b.id] = { stars: 0, at: Date.now() };
        if (!saveLog(S.mode, null, log)) { notifySaveFail('완료 기록을 저장하지'); return; }
        statsRecordComplete(b, S.mode);
      }
      openRatingSheet(b, true);
    });
  }
  function refreshTimerViews() {
    if (S.tab === 'timer') renderTimer();
    var top = modalStack[modalStack.length - 1];
    if (top && top.id === 'timerpop') refreshModal();
    updateTopTimer();
  }
  function renderTimer() {
    var panel = $('#panel-timer'); if (!panel) return;
    var v = timerView();
    if (!v) {
      panel.innerHTML = '<div class="empty card"><div class="empty-emoji">⏱️</div><b>타이머로 집중할 블록이 없어요</b><p>편집 탭에서 ‘추천 일과’를 불러오거나 블록을 먼저 만들어 주세요.</p></div>';
      updateTopTimer();
      return;
    }
    panel.innerHTML = (acPaused() ? '<div class="ac-rest-note" id="acTimerNote">' + uiIco('pauseBars', 'ac-rest-ico') + '<span>쉬는 날 · 스케줄 일시정지 중 — 타이머 종료 알림이 울리지 않아요</span></div>' : '') + timerWidgetHTML(v);
    bindTimerWidget(panel);
    updateTimerWidget(panel, v);
    updateTopTimer();
  }
  function updateTimerWidget(root, ct) {
    if (!root) return;
    var v = timerView();
    if (!v) return;
    var b = v.block;
    // 블록이 바뀌었으면(원래 시간은 시간이 지나면 자동으로 바뀜) 위젯을 새 블록으로 다시 그린다
    var wrap = root.querySelector ? root.querySelector('.timer-wrap') : null;
    if (wrap && wrap.dataset.blockId && wrap.dataset.blockId !== b.id) {
      if (root.id === 'panel-timer') { renderTimer(); return; }
      var topM = modalStack[modalStack.length - 1];
      if (topM && topM.id === 'timerpop') { refreshModal(); return; }
    }
    var tt = root.querySelector('#timerTime'); if (tt) { var ft = fmtLeft(v.remain); tt.textContent = ft; tt.classList.toggle('long', ft.length > 5); }
    var wedge = root.querySelector('#ttWedge'); if (wedge) wedge.setAttribute('d', ttWedgePath(clamp(v.frac, 0, 1)));
    var st = root.querySelector('#timerState'); if (st) st.textContent = timerStateText(v);
    var sb = root.querySelector('#timerStart'); if (sb) sb.innerHTML = timerMainBtnHTML(v);
    var bd = root.querySelector('#timerBadge'); if (bd) bd.hidden = v.mode !== 'manual';
    var hint = root.querySelector('#timerHint'); if (hint) hint.textContent = timerHintText(v);
    $$('.tm-seg', root).forEach(function (btn) { var on = btn.dataset.tmode === v.mode; btn.classList.toggle('active', on); btn.setAttribute('aria-selected', on ? 'true' : 'false'); });
    var ng = root.querySelector('#nextGuide');
    if (ng) {
      var sched = getSched(S.mode), idx = -1;
      for (var i = 0; i < sched.length; i++) if (sched[i].id === b.id) idx = i;
      var nm = nowMins();
      var nxInfo = (idx >= 0 && sched.length > 1) ? nextOf(sched, idx, nm) : null;
      if (nxInfo && nxInfo.block.id === b.id) nxInfo = null;
      var nx = nxInfo ? nxInfo.block : null;
      if (nx) {
        var ntg = tagOf(nx.tag);
        var rel = nxInfo.tomorrow ? ('내일 ' + fmtHM(nx.start) + '에 시작해요')
          : (nx.start > nm ? (fmtDur(nx.start - nm) + ' 뒤 시작해요') : '이 블록 다음 일정이에요');
        ng.innerHTML = '<div class="ng-ico" style="--tc:' + ntg.color + '">' + ntg.emoji + '</div><div class="ng-main"><small>다음 블록</small><b>' + fmtHM(nx.start) + ' ' + esc(nx.title) + '</b><span>' + fmtDur(nx.dur) + ' · ' + rel + '</span></div><span class="ng-arrow">›</span>';
        ng.onclick = function () { timerCmd('select', nx.id); refreshTimerViews(); toast('타이머를 옮겼어요 · ' + nx.title, null, null, 1800); };
      } else { ng.innerHTML = '<div class="ng-main"><small>다음 블록</small><b>오늘 일정은 여기까지예요</b></div>'; ng.onclick = null; }
    }
  }
  function updateTimerUI() {
    var v = timerView(); if (!v) return;
    if (S.tab === 'timer') { var p = $('#panel-timer'); if (p && p.querySelector('.timer-wrap')) updateTimerWidget(p, v); }
    var pop = document.querySelector('#modalRoot .timer-pop'); if (pop && pop.querySelector('.timer-wrap')) updateTimerWidget(pop, v);
  }
  /* v8: 고정 헤더 타이머 버튼 → 큰 타이머 팝업(하단 타이머 탭과 상태를 그대로 공유) */
  function openTimerPopup() {
    if (isModalOpen('timerpop')) return;
    pushModal({
      id: 'timerpop',
      cls: 'timer-pop',
      html: function () {
        var v = timerView();
        var head = '<div class="timer-pop-head"><span class="timer-pop-title">⏱ 타이머</span><button type="button" class="timer-pop-close" data-mclose="1" aria-label="타이머 닫기">✕</button></div>';
        if (!v) return head + '<div class="empty"><div class="empty-emoji">⏱️</div><b>타이머로 집중할 블록이 없어요</b><p>편집 탭에서 ‘추천 일과’를 불러오거나 블록을 먼저 만들어 주세요.</p></div>';
        return head + timerWidgetHTML(v);
      },
      bind: function (root) { bindTimerWidget(root); var v = timerView(); if (v) updateTimerWidget(root, v); }
    });
    updateTopTimer();
  }

  /* ══════════════════════════ 엄마 대신 잔소리 ══════════════════════════ */
  function navCatId() {
    var sched = getSched(S.mode); var nm = nowMins(); var info = currentInfo(sched, nm);
    var b = info.block || sched[0] || null;
    if (info.state === 'active' && blockEnd(b) > 1440 && nm < blockEnd(b) - 1440 && info.next) b = info.next.block;
    return catForBlock(b);
  }
  function currentNagCat() { return S.nagCat === 'auto' ? navCatId() : S.nagCat; }
  function getRecs() { return store.get(K.recs, {}); }
  function saveRecs(r) { store.set(K.recs, r); }
  /* v13.3: 내 목소리 카드에 보여 줄 녹음 개수(모든 상황·단계 합계) */
  function customVoiceRecCount(vid) {
    var recs = getRecs(), p = 'custom:' + vid + '|', n = 0;
    Object.keys(recs).forEach(function (k) { if (k.indexOf(p) === 0) n++; });
    return n;
  }
  function customVoicesHTML(tone) {
    var list = getCustomVoices();
    var grid;
    if (!list.length) {
      grid = '<div class="cv-empty" id="cvEmpty"><span class="cv-empty-ico" aria-hidden="true">🎙️</span><p>아직 내 목소리가 없어요.<br>아래 <b>➕ 새 목소리 만들기</b>로 엄마·아빠·할머니 목소리 슬롯을 만들어 보세요.</p></div>';
    } else {
      grid = '<div class="cv-grid" id="cvGrid">' + list.map(function (v) {
        var on = tone.isCustom && tone.customId === v.id;
        return '<article class="cv-card' + (on ? ' active' : '') + '" data-cv-card="' + esc(v.id) + '">' +
          '<button type="button" class="cv-main" data-cv-pick="' + esc(v.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
            '<span class="cv-emoji" aria-hidden="true">' + esc(v.emoji) + '</span>' +
            '<b class="cv-name">' + esc(v.name) + '</b>' +
            '<small class="cv-desc">' + esc(v.desc || '내가 직접 녹음한 목소리') + '</small>' +
            '<span class="cv-meta">🎙 녹음 ' + customVoiceRecCount(v.id) + '개' + (on ? ' · 사용 중' : '') + '</span>' +
          '</button>' +
          '<button type="button" class="cv-edit" data-cv-edit="' + esc(v.id) + '" aria-label="' + esc(v.name) + ' 이름·이모지 수정">✏️</button>' +
        '</article>';
      }).join('') + '</div>';
    }
    return grid +
      '<button type="button" class="vp-open-btn cv-add-btn" id="cvAddBtn">' +
        '<span class="vp-open-ico">➕</span>' +
        '<span class="vp-open-txt"><b>새 목소리 만들기</b><small>엄마·아빠·할머니… 이름과 이모지를 붙여 빈 슬롯을 만들어요</small></span>' +
        '<span class="vp-open-go">›</span></button>';
  }
  function renderNag() {
    var panel = $('#panel-nag'); if (!panel) return;
    clearSpeakBtn();
    var tone = activeTone();
    var cat = currentNagCat(), catObj = CAT_MAP[cat];
    var unlocked = guardianUnlocked();
    var auto = S.nagCat === 'auto';
    var recs = getRecs();
    var task = taskForCat(cat);
    var bigText = getPhrase(tone.id, cat, 'start', task);
    var bigRecKey = phraseKey(tone.id, cat, 'start');
    var catLabel = auto ? ('지금 일정 → ' + catObj.emoji + ' ' + catObj.name) : (catObj.emoji + ' ' + catObj.name);
    var packNow = tone.isPack
      ? '<div class="vp-now-badge" id="nagPackBadge"><span class="vp-now-ico">🎭</span><b>' + esc(tone.short || tone.name) + '</b><span class="vp-chip vp-chip-' + (tone.voiceTag === 'natural' ? 'natural' : 'beta') + '">' + esc(tone.voiceChip) + '</span></div>'
      : (tone.isCustom ? '<div class="vp-now-badge cv-now-badge" id="nagCustomBadge"><span class="vp-now-ico">🎙</span><b>' + esc(tone.name) + '</b><span class="vp-chip vp-chip-beta">내 목소리</span></div>' : '');
    var bigRecLabel = tone.isCustom
      ? (recs[bigRecKey] ? '🎙 내 목소리 ▶' : '🎙 아직 녹음 없음 · 눌러서 녹음')
      : (recs[bigRecKey] ? '🎙 부모 목소리 ▶' : '🎙 부모 목소리 녹음');
    panel.innerHTML =
      '<section class="nag-hero card" style="--tc:' + tone.color + '">' +
        '<div class="nag-hero-top"><span class="nag-kicker">🗣️ 엄마 대신 잔소리</span>' +
          '<button class="lock-chip' + (unlocked ? ' open' : '') + '" id="lockChip">' + (unlocked ? '🔓 보호자 모드' : '🔒 보호자 잠금') + '</button></div>' +
        packNow +
        '<div class="tone-now"><span class="tone-emoji">' + tone.emoji + '</span><div><b>' + esc(tone.name) + '</b><small>' + esc(tone.desc) + '</small></div></div>' +
        '<p class="nag-msg" id="nagBigMsg">“' + esc(bigText) + '”</p>' +
        '<div class="nag-mainbtns' + (tone.isCustom ? ' cv-stack' : '') + '">' +
          '<button class="btn btn-primary btn-big" id="nagSpeakNow">🔊 바로 듣기</button>' +
          '<button class="btn btn-soft btn-big' + (tone.isCustom && !recs[bigRecKey] ? ' norec' : '') + '" id="nagRecNow">' + bigRecLabel + '</button>' +
        '</div>' +
      '</section>' +
      '<div class="sect-title">말투 고르기 <span>4가지 + 52종 팩 · 바꾸려면 보호자 확인</span></div>' +
      '<div class="tone-grid">' + TONES.map(function (t) {
        return '<button class="tone-card' + (!tone.isPack && !tone.isCustom && t.id === tone.id ? ' active' : '') + '" data-tone="' + t.id + '"><span class="tone-emoji">' + t.emoji + '</span><b>' + t.name + '</b><small>' + t.desc + '</small></button>';
      }).join('') + '</div>' +
      '<button type="button" class="vp-open-btn' + (tone.isPack ? ' on' : '') + '" id="nagPackOpen">' +
        '<span class="vp-open-ico">🎭</span>' +
        '<span class="vp-open-txt"><b>52종 말투 팩 더 보기</b><small>' +
          (tone.isPack ? ('지금 사용 중 · ' + esc(tone.emoji + ' ' + tone.name) + ' · ' + esc(tone.voiceChip)) : '지역 가족 24 · 외국어 10 · 캐릭터 16 · 막내 동생 2') +
        '</small></span><span class="vp-open-go">›</span></button>' +
      '<div class="sect-title cv-sect-title">내 목소리 (직접 녹음) <span>무제한 · 이름 붙인 빈 슬롯</span></div>' +
      customVoicesHTML(tone) +
      '<div class="sect-title">어떤 상황인가요? <span>' + esc(catLabel) + '</span></div>' +
      '<div class="cat-scroll" id="catScroll">' +
        '<button class="cat-chip' + (auto ? ' active' : '') + '" data-cat="auto">✨ 지금 일정</button>' +
        CATS.map(function (c) { return '<button class="cat-chip' + (!auto && c.id === cat ? ' active' : '') + '" data-cat="' + c.id + '">' + c.emoji + ' ' + c.name + '</button>'; }).join('') +
      '</div>' +
      '<div class="stage-list">' + STAGES.map(function (s, i) { return nagStageHTML(s, i, tone, cat, recs, unlocked, task); }).join('') + '</div>' +
      '<div class="card auto-row"><div><b>🔔 시간 맞춰 자동으로 말해 줘요</b><small>5분 전 예고 · 정각 출동 · 지연 재알림 · 완료 칭찬</small></div>' +
        '<button class="switch' + (settings.autoAlarm ? ' on' : '') + '" id="autoAlarmToggle" role="switch" aria-checked="' + settings.autoAlarm + '" aria-label="자동 잔소리"><span></span></button></div>' +
      '<button type="button" class="nag-alarm-link" id="nagAlarmLink" data-hn-entry hidden>📱 앱 알람 설정 · 정확한 알람 켜기</button>' +
      '<div class="card fam-note"><div><b>👩 여보세요, 엄마·아빠 폰에서도 잔소리를 보낼 수 있어요</b><small>계정 없이 6자리 가족 코드로 연결</small></div><button class="btn btn-soft btn-sm" id="goFamily">가족 연결 보기 ›</button></div>';

    $('#lockChip').addEventListener('click', function () {
      if (guardianUnlocked()) { sset('hb:unlockedUntil', 0); toast('보호자 잠금을 다시 걸었어요', null, null, 1800); renderNag(); }
      else openGate('잔소리 편집·녹음 삭제는 보호자 확인이 필요해요', function () { renderNag(); });
    });
    $('#nagSpeakNow').addEventListener('click', function (e) { speak(bigText, tone.id, e.currentTarget); });
    $('#nagRecNow').addEventListener('click', function () {
      if (recs[bigRecKey]) playRec(bigRecKey, this); else openRecSheet(cat, 'start');
    });
    $$('.tone-card', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var tid = btn.dataset.tone;
        if (!tone.isPack && !tone.isCustom && tid === settings.tone) return;
        requireGuardian('말투를 바꾸려면 보호자 확인이 필요해요', function () {
          settings.tone = tid; saveSettings();
          if (selectedPackId()) saveNagPack(null);  // 기본 4말투를 고르면 52종 팩 선택은 풀린다
          if (selectedCustomVoiceId()) saveCustomVoicePick(null);  // 내 목소리 선택도 풀린다
          renderNag();
          toast('말투를 바꿨어요 · ' + TONE_MAP[tid].emoji + ' ' + TONE_MAP[tid].name, null, null, 2200);
        });
      });
    });
    var vpOpen = $('#nagPackOpen'); if (vpOpen) vpOpen.addEventListener('click', function () { openVoicePackSheet(); });
    var cvAdd = $('#cvAddBtn'); if (cvAdd) cvAdd.addEventListener('click', function () { openCustomVoiceSheet(null); });
    $$('.cv-main', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var vid = btn.dataset.cvPick;
        if (tone.isCustom && tone.customId === vid) return;
        requireGuardian('말투를 바꾸려면 보호자 확인이 필요해요', function () {
          if (selectedPackId()) saveNagPack(null);
          if (!saveCustomVoicePick(vid)) return;
          renderNag();
          var v = findCustomVoice(vid);
          toast('말투를 바꿨어요 · ' + (v ? v.emoji + ' ' + v.name : ''), null, null, 2200);
        });
      });
    });
    $$('.cv-edit', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var vid = btn.dataset.cvEdit;
        requireGuardian('내 목소리를 수정·삭제하려면 보호자 확인이 필요해요', function () { openCustomVoiceSheet(vid); });
      });
    });
    $$('.cat-chip', panel).forEach(function (btn) {
      btn.addEventListener('click', function () { S.nagCat = btn.dataset.cat; renderNag(); });
    });
    $$('.tts-btn', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var text = getPhrase(tone.id, cat, btn.dataset.stage, task);
        speak(text, tone.id, btn);
      });
    });
    $$('.rec-btn', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var stage = btn.dataset.stage; var key = phraseKey(tone.id, cat, stage);
        if (recs[key]) playRec(key, btn); else openRecSheet(cat, stage);
      });
    });
    $$('.rec-edit-btn', panel).forEach(function (btn) {
      btn.addEventListener('click', function () { openRecSheet(cat, btn.dataset.stage); });
    });
    $$('.edit-phrase-btn', panel).forEach(function (btn) {
      btn.addEventListener('click', function () { requireGuardian('잔소리 문구를 고치려면 보호자 확인이 필요해요', function () { openPhraseSheet(cat, btn.dataset.stage); }); });
    });
    $('#autoAlarmToggle').addEventListener('click', function () {
      settings.autoAlarm = !settings.autoAlarm; saveSettings();
      this.classList.toggle('on', settings.autoAlarm); this.setAttribute('aria-checked', settings.autoAlarm);
      toast(settings.autoAlarm ? '🔔 자동 잔소리를 켰어요' : '자동 잔소리를 잠깐 꺼 두었어요', null, null, 2000);
    });
    $('#goFamily').addEventListener('click', function () { switchTab('family'); });
    var sc = $('#catScroll'); if (sc) { var act = sc.querySelector('.cat-chip.active'); if (act && act.scrollIntoView) { try { act.scrollIntoView({ inline: 'center', block: 'nearest' }); } catch (e) {} } }
  }
  function nagStageHTML(s, i, tone, cat, recs, unlocked, task) {
    var key = phraseKey(tone.id, cat, s.id);
    var text = getPhrase(tone.id, cat, s.id, task);
    var hasRec = !!recs[key];
    var recLabel = tone.isCustom
      ? (hasRec ? '🎙 내 목소리 ▶' : '🎙 아직 녹음 없음 · 눌러서 녹음')
      : (hasRec ? '🎙 부모 목소리 ▶' : '🎙 부모 목소리 녹음');
    return '<div class="stage-card card" data-stage="' + s.id + '">' +
      '<div class="stage-head"><span class="stage-num">' + s.num + '</span>' +
        '<div class="stage-name"><b>' + s.label + '</b><small>' + s.sub + '</small></div><span class="stage-when">' + s.when + '</span></div>' +
      '<p class="stage-text">' + esc(text) + '</p>' +
      '<div class="stage-btns">' +
        '<button class="btn btn-soft btn-sm tts-btn" data-stage="' + s.id + '">🔊 듣기</button>' +
        '<button class="btn btn-soft btn-sm rec-btn' + (hasRec ? ' has' : '') + (tone.isCustom && !hasRec ? ' norec' : '') + '" data-stage="' + s.id + '">' + recLabel + '</button>' +
        (hasRec ? '<button class="btn btn-ghost btn-sm rec-edit-btn" data-stage="' + s.id + '" aria-label="다시 녹음·삭제">✏️ 다시 녹음</button>' : '') +
        (unlocked ? '<button class="btn btn-ghost btn-sm edit-phrase-btn" data-stage="' + s.id + '">✏️ 문구 수정</button>' : '') +
      '</div>' +
    '</div>';
  }

  /* ---------- v11: 🎭 52종 말투 팩 더 보기 시트 ---------- */
  function vpPreviewCtx(cat) {
    var cid = cat || 'math';
    var catObj = CAT_MAP[cid] || { name: '수학 집중' };
    return { task: catObj.name, catId: cid, label: catObj.name };
  }
  function vpCardHTML(p, activeId, ctx) {
    var isOn = activeId === p.id;
    var ls = VP.rawLines(p, ctx);
    var nums = ['①', '②', '③', '④'];
    var langTag = p.lang + (p.regionName ? ' · ' + p.regionName : '');
    return '<article class="vp-card' + (isOn ? ' active' : '') + '" data-pack="' + esc(p.id) + '">' +
      '<div class="vp-card-head">' +
        '<span class="vp-emoji" aria-hidden="true">' + p.emoji + '</span>' +
        '<div class="vp-title"><b>' + esc(p.name) + '</b><small>' + esc(p.desc) + '</small></div>' +
      '</div>' +
      '<div class="vp-meta"><span class="vp-lang">' + esc(langTag) + '</span>' +
        '<span class="vp-chip vp-chip-' + (p.voiceTag === 'natural' ? 'natural' : 'beta') + '">' + esc(p.voiceChip) + '</span>' +
        (isOn ? '<span class="vp-inuse">✓ 사용 중</span>' : '') + '</div>' +
      '<ol class="vp-lines">' + ls.map(function (t, i) {
        return '<li><span class="vp-num">' + nums[i] + '</span><span class="vp-line-txt">' + esc(t) + '</span></li>';
      }).join('') + '</ol>' +
      '<div class="vp-actions">' +
        '<button type="button" class="btn btn-soft btn-sm vp-listen" data-pack="' + esc(p.id) + '">🔊 미리 듣기</button>' +
        '<button type="button" class="btn ' + (isOn ? 'btn-soft' : 'btn-primary') + ' btn-sm vp-pick" data-pack="' + esc(p.id) + '"' + (isOn ? ' disabled' : '') + '>' + (isOn ? '✓ 사용 중' : '이 말투 고르기') + '</button>' +
      '</div>' +
    '</article>';
  }
  function openVoicePackSheet() {
    if (!VP) { toast('말투 팩 데이터를 불러오지 못했어요', null, null, 2200); return; }
    var st = { tab: 'all', q: '' };
    var curId = selectedPackId() || '';
    var ctx = vpPreviewCtx();
    function visibleList() {
      var q = st.q.trim().toLowerCase();
      return VP.PACKS.filter(function (p) {
        if (st.tab !== 'all' && p.group !== st.tab) return false;
        if (!q) return true;
        var hay = [p.name, p.short, p.id, p.lang, p.regionName, p.desc, p.voiceChip, VP.groupName(p.group)].join(' ').toLowerCase();
        return hay.indexOf(q) !== -1;
      });
    }
    function listHTML() {
      var list = visibleList();
      if (!list.length) return '<div class="vp-empty">‘' + esc(st.q) + '’ 검색 결과가 없어요. 다른 말로 찾아보세요.</div>';
      return list.map(function (p) { return vpCardHTML(p, curId, ctx); }).join('');
    }
    function countTxt() {
      var list = visibleList();
      return list.length + '개 팩' + (st.tab !== 'all' ? ' · ' + VP.groupName(st.tab) : '');
    }
    pushModal({
      id: 'voicepacks',
      cls: 'vp-sheet',
      html: function () {
        return '<div class="sheet-grip"></div>' +
          '<h2 class="sheet-title">🎭 52종 말투 팩</h2>' +
          '<p class="sheet-sub">지역 가족 24 · 외국어 10 · 캐릭터 16 · 막내 동생 2 — 고르면 「잔소리」와 알람이 이 말투로 바뀌어요.</p>' +
          '<div class="vp-search"><input class="f-input f-sm" id="vpSearch" type="search" placeholder="🔍 말투 팩 찾기 (예: 경상, 영어, 쌤, 할머니)" value="' + esc(st.q) + '" autocomplete="off" aria-label="말투 팩 검색"></div>' +
          '<div class="vp-tabs" id="vpTabs" role="tablist">' + VP.GROUPS.map(function (g) {
            return '<button type="button" class="vp-tab' + (st.tab === g.id ? ' active' : '') + '" role="tab" data-g="' + g.id + '">' + g.name + ' ' + g.count + '</button>';
          }).join('') + '</div>' +
          '<div class="vp-hint">💡 <b>사투리 글자 팩</b>·<b>캐릭터 말투</b>는 기기 목소리가 억양·음색을 완전히 따라 하진 못해요. 글자와 말투 맛으로 즐겨 주세요. <b>자연 목소리</b>는 깔끔하게 읽혀요.</div>' +
          '<div class="vp-count" id="vpCount">' + countTxt() + '</div>' +
          '<div class="vp-list" id="vpList">' + listHTML() + '</div>' +
          '<button type="button" class="btn btn-ghost btn-block vp-base-btn" id="vpUseBase">기본 4말투 쓰기</button>';
      },
      bind: function (root) {
        var search = $('#vpSearch', root);
        function refresh() {
          var list = $('#vpList', root); if (list) list.innerHTML = listHTML();
          var c = $('#vpCount', root); if (c) c.textContent = countTxt();
          $$('.vp-tab', root).forEach(function (b) { b.classList.toggle('active', b.dataset.g === st.tab); });
        }
        if (search) search.addEventListener('input', function () { st.q = search.value || ''; refresh(); });
        $$('.vp-tab', root).forEach(function (b) {
          b.addEventListener('click', function () { st.tab = b.dataset.g; refresh(); });
        });
        var listEl = $('#vpList', root);
        if (listEl) listEl.addEventListener('click', function (e) {
          var t = e.target;
          var lb = t && t.closest ? t.closest('.vp-listen') : null;
          if (lb) {
            var pid = lb.dataset.pack, p = VP.get(pid); if (!p) return;
            var line = VP.line(p, 1, ctx, null);  // ② 정각 출동 대표 문장 미리 듣기
            speak(line, 'pack:' + pid, lb);
            return;
          }
          var pb = t && t.closest ? t.closest('.vp-pick') : null;
          if (pb) {
            var pid2 = pb.dataset.pack; if (!pid2 || pid2 === curId) return;
            requireGuardian('말투를 바꾸려면 보호자 확인이 필요해요', function () {
              if (!saveNagPack(pid2)) return;
              if (selectedCustomVoiceId()) saveCustomVoicePick(null);  // 52종 팩을 고르면 내 목소리 선택은 풀린다
              curId = pid2;
              var pp = VP.get(pid2);
              popModal();
              if (S.tab === 'nag') renderNag(); else renderTab();
              toast('말투를 바꿨어요 · 🎭 ' + pp.name + ' · ' + pp.voiceChip, null, null, 2400);
            });
          }
        });
        var baseBtn = $('#vpUseBase', root);
        if (baseBtn) baseBtn.addEventListener('click', function () {
          if (!selectedPackId()) { popModal(); return; }
          requireGuardian('말투를 바꾸려면 보호자 확인이 필요해요', function () {
            saveNagPack(null); curId = '';
            popModal();
            if (S.tab === 'nag') renderNag(); else renderTab();
            toast('기본 4말투로 돌아왔어요', null, null, 2000);
          });
        });
      }
    });
  }

  /* ---------- 녹음 저장(IndexedDB) ---------- */
  function idbOpen() {
    return new Promise(function (res, rej) {
      try {
        var req = indexedDB.open('haru-block-media', 1);
        req.onupgradeneeded = function () { try { req.result.createObjectStore('rec'); } catch (e) {} };
        req.onsuccess = function () { res(req.result); };
        req.onerror = function () { rej(req.error); };
      } catch (e) { rej(e); }
    });
  }
  function idbPut(key, blob) {
    return idbOpen().then(function (db) {
      return new Promise(function (res, rej) {
        var tx = db.transaction('rec', 'readwrite'); tx.objectStore('rec').put(blob, key);
        tx.oncomplete = function () { db.close(); res(true); }; tx.onerror = function () { db.close(); rej(tx.error); };
      });
    });
  }
  function idbGet(key) {
    return idbOpen().then(function (db) {
      return new Promise(function (res, rej) {
        var tx = db.transaction('rec', 'readonly'); var rq = tx.objectStore('rec').get(key);
        rq.onsuccess = function () { db.close(); res(rq.result || null); }; rq.onerror = function () { db.close(); rej(rq.error); };
      });
    });
  }
  function idbDel(key) {
    return idbOpen().then(function (db) {
      return new Promise(function (res, rej) {
        var tx = db.transaction('rec', 'readwrite'); tx.objectStore('rec').delete(key);
        tx.oncomplete = function () { db.close(); res(true); }; tx.onerror = function () { db.close(); rej(tx.error); };
      });
    });
  }
  function playRec(key, btn) {
    idbGet(key).then(function (blob) {
      if (!blob) { toast('저장된 부모 목소리가 없어요', null, null, 2000); return; }
      stopAudio();
      var url = URL.createObjectURL(blob);
      var au = new Audio(url); curAudio = { au: au, url: url };
      window.__hbLastRecPlayed = key;
      au.onended = function () { try { URL.revokeObjectURL(url); } catch (e) {} if (curAudio && curAudio.au === au) curAudio = null; };
      var p = au.play();
      if (p && p.catch) p.catch(function () { toast('소리를 재생하지 못했어요. 한 번 더 눌러 주세요', null, null, 2200); });
      if (btn) { btn.classList.add('speaking'); setTimeout(function () { btn.classList.remove('speaking'); }, 1400); }
    }).catch(function () { toast('녹음을 불러오지 못했어요', null, null, 2200); });
  }
  function openRecSheet(cat, stage) {
    var tone = activeTone(), toneId = tone.id;
    var key = phraseKey(toneId, cat, stage);
    var text = getPhrase(toneId, cat, stage, taskForCat(cat));
    var stObj = STAGES[0]; STAGES.forEach(function (s) { if (s.id === stage) stObj = s; });
    var catObj = CAT_MAP[cat] || CATS[0];
    var st = { phase: 'idle', msg: '', sec: 0, blob: null, stream: null, mr: null, chunks: [], timer: 0, discard: false };
    function cleanup() {
      if (st.timer) { clearInterval(st.timer); st.timer = 0; }
      try { if (st.mr && st.mr.state !== 'inactive') st.mr.stop(); } catch (e) {}
      try { if (st.stream) st.stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {}
      st.stream = null; st.phase = 'idle';
    }
    function render() {
      var has = !!getRecs()[key] || !!st.blob;
      var recTxt = st.phase === 'recording' ? ('■ 녹음 중지 (' + st.sec + '초)') : (st.blob ? '● 다시 녹음' : '● 녹음 시작');
      var idleMsg = tone.isCustom
        ? '아래 버튼을 누르면 이 문장을 ‘' + esc(tone.name) + '’ 목소리로 녹음할 수 있어요.'
        : '아래 버튼을 누르면 이 문장을 내 목소리로 녹음할 수 있어요.';
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">' + (tone.isCustom ? ('🎙 ' + esc(tone.name) + ' 녹음') : '🎙 부모 목소리 녹음') + '</h2>' +
        '<p class="sheet-sub">' + tone.emoji + ' ' + tone.name + ' · ' + catObj.emoji + ' ' + catObj.name + ' · ' + stObj.num + ' ' + stObj.label + '</p>' +
        '<div class="rec-phrase">“' + esc(text) + '”</div>' +
        '<div class="rec-status" id="recStatus">' + (st.msg ? esc(st.msg) : (st.phase === 'recording' ? '녹음 중… 최대 30초' : (has ? '저장된 녹음이 있어요. 미리듣기로 확인해 보세요.' : idleMsg))) + '</div>' +
        '<div class="rec-controls">' +
          '<button class="btn ' + (st.phase === 'recording' ? 'btn-danger-soft' : 'btn-primary') + ' btn-big" id="recToggle">' + recTxt + '</button>' +
          '<button class="btn btn-soft btn-big" id="recPlay"' + (has ? '' : ' disabled') + '>' + uiIco('play') + '<span>미리듣기</span></button>' +
        '</div>' +
        '<button class="btn btn-danger-soft btn-sm btn-block" id="recDelete"' + (getRecs()[key] ? '' : ' disabled') + ' style="margin-top:8px">🗑 저장된 녹음 삭제 (보호자 확인)</button>' +
        '<p class="privacy-note" style="margin-top:10px;text-align:center">녹음은 <b>이 기기 안에만</b> 저장돼요(IndexedDB · 외부 전송 없음).</p>' +
        '<button class="btn btn-ghost btn-block" id="recClose" style="margin-top:8px">닫기</button>';
    }
    function startRec() {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof window.MediaRecorder === 'undefined') {
        st.msg = '이 환경에서는 마이크 녹음을 지원하지 않아요. 크롬·사파리 브라우저로 열면 부모 목소리를 녹음할 수 있어요.';
        refreshModal(); return;
      }
      st.msg = '마이크 권한을 확인하고 있어요…'; refreshModal();
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        st.stream = stream;
        var mime = '';
        try {
          if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) mime = 'audio/webm;codecs=opus';
          else if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported('audio/webm')) mime = 'audio/webm';
          else if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported('audio/mp4')) mime = 'audio/mp4';
        } catch (e) {}
        var mr;
        try { mr = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream); } catch (e) { mr = new MediaRecorder(stream); }
        st.mr = mr; st.chunks = []; st.phase = 'recording'; st.sec = 0; st.msg = '';
        mr.ondataavailable = function (ev) { if (ev.data && ev.data.size) st.chunks.push(ev.data); };
        mr.onstop = function () {
          try { if (st.stream) st.stream.getTracks().forEach(function (t) { t.stop(); }); } catch (e) {}
          st.stream = null;
          if (st.timer) { clearInterval(st.timer); st.timer = 0; }
          st.phase = 'idle';
          if (st.discard) { st.discard = false; st.blob = null; st.msg = ''; return; }
          var blob = new Blob(st.chunks, { type: mr.mimeType || mime || 'audio/webm' });
          st.blob = blob;
          idbPut(key, blob).then(function () {
            var r = getRecs(); r[key] = { sec: st.sec, at: Date.now() }; saveRecs(r);
            st.msg = '저장 완료! 미리듣기로 확인해 보세요. (이 기기에만 저장)';
            refreshModal(); renderNag();
            try { var u = URL.createObjectURL(blob); var au = new Audio(u); window.__hbLastRecPlayed = key; au.play().catch(function () {}); au.onended = function () { URL.revokeObjectURL(u); }; } catch (e) {}
          }).catch(function () { st.msg = '녹음을 저장하지 못했어요(저장 공간을 확인해 주세요).'; refreshModal(); });
        };
        mr.start();
        window.__hbRecording = true;
        st.timer = setInterval(function () {
          st.sec++;
          if (st.sec >= 30) { stopRec(); return; }
          var el = $('#recToggle'); if (el) el.textContent = '■ 녹음 중지 (' + st.sec + '초)';
          var rs = $('#recStatus'); if (rs) rs.textContent = '녹음 중… 최대 30초 (' + st.sec + '초)';
        }, 1000);
        refreshModal();
      }).catch(function (err) {
        var n = err && err.name;
        if (n === 'NotAllowedError' || n === 'SecurityError') st.msg = '마이크 권한이 필요해요. 주소창 옆 자물쇠에서 마이크를 “허용”으로 바꾼 뒤 다시 눌러 주세요.';
        else if (n === 'NotFoundError' || n === 'DevicesNotFoundError') st.msg = '마이크를 찾지 못했어요. 마이크가 연결되어 있는지 확인해 주세요.';
        else st.msg = '녹음을 시작하지 못했어요. 브라우저(크롬·사파리)에서 다시 시도해 주세요.';
        refreshModal();
      });
    }
    function stopRec() {
      if (st.mr && st.mr.state !== 'inactive') { try { st.mr.stop(); } catch (e) {} }
      else { st.phase = 'idle'; refreshModal(); }
    }
    pushModal({
      id: 'rec',
      html: render,
      bind: function (root) {
        $('#recToggle', root).addEventListener('click', function () { if (st.phase === 'recording') stopRec(); else startRec(); });
        $('#recPlay', root).addEventListener('click', function () {
          if (st.blob) { try { var u = URL.createObjectURL(st.blob); var au = new Audio(u); window.__hbLastRecPlayed = key; au.play().catch(function () {}); au.onended = function () { URL.revokeObjectURL(u); }; } catch (e) {} return; }
          playRec(key, this);
        });
        $('#recDelete', root).addEventListener('click', function () {
          if (!getRecs()[key]) return;
          requireGuardian('녹음 삭제는 보호자 확인이 필요해요', function () {
            idbDel(key).catch(function () {}).then(function () {
              var r = getRecs(); delete r[key]; saveRecs(r); st.blob = null; st.msg = '녹음을 삭제했어요.';
              refreshModal(); renderNag(); toast('녹음을 삭제했어요', null, null, 1800);
            });
          });
        });
        $('#recClose', root).addEventListener('click', function () { popModal(); });
      },
      onClose: function () { if (st.mr && st.mr.state !== 'inactive') st.discard = true; cleanup(); window.__hbRecording = false; }
    });
  }
  /* ---------- v13.3: ➕ 새 목소리 만들기 · 이름/이모지/설명 수정 · 슬롯 삭제 ---------- */
  function deleteCustomVoice(id) {
    if (!findCustomVoice(id)) return false;
    var wasSelected = selectedCustomVoiceId() === id;
    var list = getCustomVoices().filter(function (v) { return v.id !== id; });
    if (!saveCustomVoices(list)) { notifySaveFail('목소리 슬롯을 삭제하지'); return false; }
    // 이 슬롯의 녹음 키('custom:<id>|…')를 hb:recs:v1 · IndexedDB 에서 함께 정리
    var prefix = 'custom:' + id + '|';
    var recs = getRecs(), rChanged = false;
    Object.keys(recs).forEach(function (k) {
      if (k.indexOf(prefix) === 0) { delete recs[k]; rChanged = true; try { idbDel(k).catch(function () {}); } catch (e) {} }
    });
    if (rChanged) saveRecs(recs);
    // 이 슬롯에서 고쳐 둔 문구도 함께 정리
    var cm = getCustomMap(), cChanged = false;
    Object.keys(cm).forEach(function (k) { if (k.indexOf(prefix) === 0) { delete cm[k]; cChanged = true; } });
    if (cChanged) store.set(K.custom, cm);
    if (wasSelected) saveCustomVoicePick(null);
    famSnapSoon();
    return true;
  }
  function openCustomVoiceSheet(editId) {
    var editing = editId ? findCustomVoice(editId) : null;
    if (editId && !editing) { toast('목소리 슬롯을 찾지 못했어요', null, null, 2000); return; }
    var st = { name: editing ? editing.name : '', emoji: editing ? editing.emoji : CUSTOM_VOICE_EMOJIS[0], desc: editing ? (editing.desc || '') : '', err: '' };
    function html() {
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">' + (editing ? '✏️ 목소리 수정' : '➕ 새 목소리 만들기') + '</h2>' +
        '<p class="sheet-sub">' + (editing ? '이름·이모지·한 줄 설명을 바꿔요.' : '이름을 붙여 빈 목소리 슬롯을 만들어요. 그다음 상황별·4단계 문장을 직접 녹음할 수 있어요.') + '</p>' +
        '<label class="cv-label" for="cvName">이름 <span>필수 · 1~16자</span></label>' +
        '<input class="f-input" id="cvName" type="text" maxlength="16" autocomplete="off" placeholder="예: 엄마 목소리, 아빠 목소리, 할머니" aria-label="목소리 이름" value="' + esc(st.name) + '">' +
        '<div class="cv-count-row"><span id="cvNameCount">' + st.name.length + '/16</span></div>' +
        '<div class="cv-label">이모지</div>' +
        '<div class="cv-emoji-grid" id="cvEmojiGrid" role="group" aria-label="목소리 이모지 고르기">' + CUSTOM_VOICE_EMOJIS.map(function (e) {
          return '<button type="button" class="cv-emoji-chip' + (st.emoji === e ? ' active' : '') + '" data-cv-emoji="' + e + '" aria-pressed="' + (st.emoji === e ? 'true' : 'false') + '">' + e + '</button>';
        }).join('') + '</div>' +
        '<label class="cv-label" for="cvDesc">한 줄 설명 <span>선택</span></label>' +
        '<input class="f-input" id="cvDesc" type="text" maxlength="30" autocomplete="off" placeholder="예: 부드럽게 깨워 주는 진짜 엄마 목소리" aria-label="목소리 한 줄 설명" value="' + esc(st.desc) + '">' +
        '<div class="edit-err cv-err" id="cvErr" role="alert">' + esc(st.err) + '</div>' +
        '<div class="sheet-actions cv-actions">' +
          (editing ? '<button type="button" class="btn btn-danger-soft" id="cvDelete">🗑 삭제</button>' : '') +
          '<button type="button" class="btn btn-ghost" data-mclose="1">취소</button>' +
          '<button type="button" class="btn btn-primary" id="cvSave">' + (editing ? '저장' : '만들기') + '</button>' +
        '</div>' +
        (editing ? '<p class="privacy-note" style="margin-top:8px;text-align:center">삭제하면 이 목소리의 녹음·문구 수정도 함께 지워져요.</p>' : '');
    }
    pushModal({
      id: 'customvoice',
      html: html,
      bind: function (root) {
        var nameEl = $('#cvName', root), descEl = $('#cvDesc', root), cntEl = $('#cvNameCount', root), errEl = $('#cvErr', root);
        function setErr(t) { st.err = t || ''; if (errEl) errEl.textContent = st.err; }
        if (nameEl) nameEl.addEventListener('input', function () {
          st.name = nameEl.value || ''; if (cntEl) cntEl.textContent = (st.name.length) + '/16'; if (st.err) setErr('');
        });
        if (descEl) descEl.addEventListener('input', function () { st.desc = descEl.value || ''; });
        $$('.cv-emoji-chip', root).forEach(function (btn) {
          btn.addEventListener('click', function () {
            st.emoji = btn.dataset.cvEmoji || CUSTOM_VOICE_EMOJIS[0];
            $$('.cv-emoji-chip', root).forEach(function (b) {
              var on = b === btn; b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
            });
          });
        });
        var saveBtn = $('#cvSave', root);
        if (saveBtn) saveBtn.addEventListener('click', function () {
          var name = String((nameEl && nameEl.value) || st.name || '').trim();
          var desc = String((descEl && descEl.value) || st.desc || '').trim().slice(0, 30);
          if (!name) { setErr('목소리 이름을 적어 주세요'); if (nameEl) { try { nameEl.focus(); } catch (e) {} } return; }
          if (name.length > 16) { setErr('이름은 16자 이하로 적어 주세요'); return; }
          var list = getCustomVoices();
          var dup = list.some(function (v) { return (!editing || v.id !== editing.id) && v.name.toLowerCase() === name.toLowerCase(); });
          if (dup) { setErr('같은 이름의 목소리가 이미 있어요'); return; }
          if (editing) {
            list = list.map(function (v) { return v.id === editing.id ? { id: v.id, name: name, emoji: st.emoji || v.emoji, desc: desc, createdAt: v.createdAt } : v; });
            if (!saveCustomVoices(list)) { setErr('저장 공간이 부족해 수정하지 못했어요'); return; }
            popModal(); renderNag();
            toast('목소리를 수정했어요 · ' + (st.emoji || '') + ' ' + name, null, null, 2000);
          } else {
            var id = 'cv' + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36);
            list.push({ id: id, name: name, emoji: st.emoji || CUSTOM_VOICE_EMOJIS[0], desc: desc, createdAt: Date.now() });
            if (!saveCustomVoices(list)) { setErr('저장 공간이 부족해 새 목소리를 만들지 못했어요'); return; }
            popModal(); renderNag();
            toast('새 목소리를 만들었어요 · 카드를 눌러 사용하고 녹음해 보세요', null, null, 2600);
          }
        });
        var delBtn = $('#cvDelete', root);
        if (delBtn) delBtn.addEventListener('click', function () {
          requireGuardian('목소리 슬롯을 삭제하려면 보호자 확인이 필요해요', function () {
            var nm = editing ? editing.name : '';
            if (!deleteCustomVoice(editing.id)) return;
            popModal(); renderNag();
            toast('목소리 슬롯을 삭제했어요' + (nm ? ' · ' + nm : ''), null, null, 2200);
          });
        });
      }
    });
  }
  function openPhraseSheet(cat, stage) {
    var tone = activeTone(), toneId = tone.id;
    var key = phraseKey(toneId, cat, stage);
    var def = defaultPhrase(toneId, cat, stage);
    var cur = getCustomMap()[key] || def;
    var stObj = STAGES[0]; STAGES.forEach(function (s) { if (s.id === stage) stObj = s; });
    pushModal({
      id: 'phrase',
      html: function () {
        return '<div class="sheet-grip"></div><h2 class="sheet-title">✏️ 잔소리 문구 수정</h2>' +
          '<p class="sheet-sub">' + tone.emoji + ' ' + tone.name + ' · ' + (CAT_MAP[cat] || CATS[0]).emoji + ' ' + (CAT_MAP[cat] || CATS[0]).name + ' · ' + stObj.num + ' ' + stObj.label + '</p>' +
          '<textarea class="f-input" id="phraseInput" maxlength="140" rows="4">' + esc(cur) + '</textarea>' +
          '<div class="sheet-actions" style="margin-top:12px">' +
            '<button class="btn btn-ghost" data-mclose="1">취소</button>' +
            '<button class="btn btn-ghost" id="phraseReset">기본 문구</button>' +
            '<button class="btn btn-primary" id="phraseSave">저장</button>' +
          '</div>';
      },
      bind: function (root) {
        $('#phraseSave', root).addEventListener('click', function () {
          var v = ($('#phraseInput', root).value || '').trim();
          var cm = getCustomMap();
          if (!v || v === def) delete cm[key]; else cm[key] = v;
          store.set(K.custom, cm); popModal(); renderNag(); toast('문구를 저장했어요', null, null, 1800);
        });
        $('#phraseReset', root).addEventListener('click', function () {
          var cm = getCustomMap(); delete cm[key]; store.set(K.custom, cm); popModal(); renderNag(); toast('기본 문구로 되돌렸어요', null, null, 1800);
        });
      }
    });
  }

  /* ---------- 잔소리 알림 배너 · 자동 알림 ---------- */
  var alarmTimer = 0;
  function showAlarmBanner(o) {
    var el = $('#alarmBanner'); if (!el) return;
    el.innerHTML = '<div class="alarm-emoji">' + (o.emoji || '🗣️') + '</div><div class="alarm-body"><div class="alarm-kicker">' + esc(o.kicker || '엄마 대신 잔소리') + (o.badge ? ' <span class="alarm-badge">' + esc(o.badge) + '</span>' : '') + '</div><div class="alarm-text">' + esc(o.text || '') + '</div></div><button class="alarm-close" aria-label="알림 닫기">✕</button>';
    el.classList.add('show');
    var cl = el.querySelector('.alarm-close'); if (cl) cl.onclick = function () { el.classList.remove('show'); };
    clearTimeout(alarmTimer); alarmTimer = setTimeout(function () { el.classList.remove('show'); }, o.ms || 14000);
  }
  function fireAlarm(b, stage) {
    if (acPaused()) return;  // v13.4: 쉬는 날 — 잔소리·알람 완전 정지
    var silent = acMuted();  // v13.4: 알람 소리만 끔 — 배너만 조용히, 소리·TTS·진동 정지
    var tone = activeTone(), toneId = tone.id;
    var cat = catForBlock(b), text = getPhrase(toneId, cat, stage, b.title);
    var sObj = STAGES[0]; STAGES.forEach(function (s) { if (s.id === stage) sObj = s; });
    var key = phraseKey(toneId, cat, stage);
    var badge = tone.isPack ? ('🎭 52종 팩 · ' + (tone.voiceChip || '')) : (tone.isCustom ? '🎙 내 목소리' : '');
    showAlarmBanner({ emoji: tone.emoji, kicker: tone.name + ' · ' + sObj.num + ' ' + sObj.label + ' · ' + b.title, text: text, badge: (silent ? '🔇 소리 끔 · ' : '') + badge });
    if (!silent) { vibrate([150, 80, 150]); ensureAudio(); beep(1); if (getRecs()[key]) playRec(key, null); else speak(text, toneId, null); }
    window.__hbLastAlarm = { stage: stage, blockId: b.id, text: text, at: Date.now(), voice: toneId, packId: tone.packId || null, badge: badge, muted: silent };
  }
  var alarmBusy = false;
  function checkAlarms() {
    if (acPaused()) return;  // v13.4: 쉬는 날 — 자동 알람·잔소리 정지
    if (alarmBusy || !settings.autoAlarm) return;
    var now = new Date(), nm = nowMins(now), sched = getSched(S.mode); if (!sched.length) return;
    var fk = K.fired(S.mode, dateKey(now)); var fired = store.get(fk, {}); var log = getLog(S.mode);
    for (var i = 0; i < sched.length; i++) {
      var b = sched[i], stt = b.start, en = stt + b.dur;
      var f = fired[b.id] || (fired[b.id] = {});
      if (nm >= stt - 5 && nm < stt && !f.before) { f.before = true; store.set(fk, fired); fireAlarm(b, 'before'); return; }
      if (nm >= stt && nm < stt + 3 && !f.start) { f.start = true; store.set(fk, fired); fireAlarm(b, 'start'); return; }
      var lateAt = stt + Math.max(5, Math.round(b.dur / 3));
      if (nm >= lateAt && nm < Math.min(en, lateAt + 2) && !log[b.id] && !f.late) { f.late = true; store.set(fk, fired); fireAlarm(b, 'late'); return; }
    }
  }

  /* ══════════════════════════ 가족 연결 (6자리 코드 · P2P) ══════════════════════════ */
  var FAM_PREFIX = 'harublock-v2-';
  var FAM = {
    role: 'kid', connected: false, status: 'idle', err: '', code: '', preview: false,
    peer: null, conn: null, mirror: null, viewMode: null, clockOffset: 0, sig: '', joinTimer: 0, snapTimer: 0
  };
  (function () {
    var sv = store.get(K.fam, {});
    if (sv.role === 'parent') FAM.role = 'parent';
    if (sv.preview) FAM.preview = true;
    if (sv.viewMode && MODE_MAP[sv.viewMode]) FAM.viewMode = sv.viewMode;
  })();
  function saveFam() { store.set(K.fam, { role: FAM.role, preview: FAM.preview, viewMode: FAM.viewMode }); }
  function adoptRemoteSets(list) {
    if (!Array.isArray(list)) return;
    list.forEach(function (s) {
      if (!s || !s.id) return;
      if (!MODE_MAP[s.id]) MODE_MAP[s.id] = { id: String(s.id), name: String(s.name || '세트'), emoji: String(s.emoji || '🗂️') };
    });
  }
  function buildSnap() {
    var scheds = {}; MODES.forEach(function (m) { scheds[m.id] = getSched(m.id); });
    return { t: 'snap', v: 1, now: Date.now(), today: dateKey(), activeMode: S.mode, scheds: scheds, log: getLog(S.mode), timer: getTimer(), settings: { tone: settings.tone, nagPack: selectedPackId() }, sets: SETS.map(cloneSet) };
  }
  function famResetPeer() {
    clearTimeout(FAM.joinTimer);
    try { if (FAM.conn) FAM.conn.close(); } catch (e) {}
    try { if (FAM.peer) FAM.peer.destroy(); } catch (e) {}
    FAM.peer = null; FAM.conn = null; FAM.connected = false;
  }
  function famNewCode() { var c; do { c = String(Math.floor(100000 + Math.random() * 900000)); } while (c === FAM.code); return c; }
  var peerLibState = 0; // 0 없음 · 1 불러오는 중 · 2 준비 · 3 실패
  function loadPeerLib(cb) {
    if (window.Peer) { peerLibState = 2; cb(true); return; }
    if (peerLibState === 1) {
      var waited = 0;
      var iv = setInterval(function () {
        waited += 120;
        if (window.Peer) { clearInterval(iv); cb(true); }
        else if (waited > 9000) { clearInterval(iv); if (!window.Peer) cb(false); }
      }, 120);
      return;
    }
    peerLibState = 1;
    var done = false;
    function fin(ok) { if (done) return; done = true; peerLibState = ok ? 2 : 3; cb(ok); }
    try {
      var sc = document.createElement('script');
      sc.src = 'vendor/peerjs.min.js';
      sc.async = true;
      sc.onload = function () { fin(!!window.Peer); };
      sc.onerror = function () { fin(false); };
      document.head.appendChild(sc);
      setTimeout(function () { fin(!!window.Peer); }, 9000);
    } catch (e) { fin(false); }
  }
  function famHostStart(retry) {
    famResetPeer();
    var code = famNewCode(); FAM.code = code; FAM.status = 'connecting'; FAM.err = ''; FAM.preview = false;
    if (FAM.role !== 'kid') { FAM.role = 'kid'; saveFam(); }
    renderTab();
    loadPeerLib(function (ok) {
      if (!ok) { FAM.status = 'error'; FAM.err = '연결 기능을 불러오지 못했어요. 인터넷 연결을 확인해 주세요.'; renderTab(); return; }
      var peer;
      try { peer = new window.Peer(FAM_PREFIX + code, { debug: 0 }); }
      catch (e) { FAM.status = 'error'; FAM.err = '연결을 시작하지 못했어요. 잠시 뒤 다시 시도해 주세요.'; renderTab(); return; }
      FAM.peer = peer;
      peer.on('open', function () { if (FAM.peer !== peer) return; FAM.status = 'waiting'; renderTab(); });
      peer.on('connection', function (conn) {
        if (FAM.peer !== peer) return;
        if (FAM.conn && FAM.conn.open) { try { conn.close(); } catch (e) {} return; }
        FAM.conn = conn; famWire(conn);
      });
      peer.on('error', function (err) {
        if (FAM.peer !== peer) return;
        var type = err && err.type;
        if (type === 'unavailable-id' && !(retry > 0)) { setTimeout(function () { famHostStart((retry || 0) + 1); }, 350); return; }
        if (type === 'peer-unavailable') return;
        FAM.err = (type === 'webrtc' || type === 'negotiation' || type === 'network' || type === 'server-error' || type === 'socket-error')
          ? '연결 서비스에 닿지 못했어요. 두 폰의 인터넷(와이파이·데이터)을 확인해 주세요.'
          : '연결에 문제가 생겼어요. 다시 시도해 주세요.';
        FAM.status = 'error'; famResetPeer(); renderTab();
      });
      peer.on('disconnected', function () { if (FAM.peer === peer) { try { peer.reconnect(); } catch (e) {} } });
    });
  }
  function famHostStop() {
    famResetPeer(); FAM.status = 'idle'; FAM.code = ''; FAM.err = ''; FAM.mirror = null; FAM.sig = '';
    if (S.tab === 'family') renderFamily(); else renderTabbar();
  }
  function famJoin(rawCode) {
    var code = String(rawCode || '').replace(/\D/g, '').slice(0, 6);
    if (code.length !== 6) { FAM.err = '6자리 가족 코드를 입력해 주세요.'; FAM.status = 'error'; renderFamily(); return; }
    famResetPeer();
    FAM.code = code; FAM.status = 'connecting'; FAM.err = ''; FAM.preview = false; FAM.mirror = null; FAM.sig = '';
    if (FAM.role !== 'parent') { FAM.role = 'parent'; }
    saveFam(); renderFamily();
    loadPeerLib(function (ok) {
      if (!ok) { FAM.err = '연결 기능을 불러오지 못했어요. 인터넷 연결을 확인해 주세요.'; FAM.status = 'error'; renderFamily(); return; }
      var peer;
      try { peer = new window.Peer(null, { debug: 0 }); }
      catch (e) { FAM.status = 'error'; FAM.err = '연결을 시작하지 못했어요. 다시 시도해 주세요.'; renderFamily(); return; }
      FAM.peer = peer;
      peer.on('open', function () {
        if (FAM.peer !== peer) return;
        var conn;
        try { conn = peer.connect(FAM_PREFIX + code, { reliable: true }); }
        catch (e) { FAM.status = 'error'; FAM.err = '연결하지 못했어요. 다시 시도해 주세요.'; renderFamily(); return; }
        FAM.conn = conn; famWire(conn);
        clearTimeout(FAM.joinTimer);
        FAM.joinTimer = setTimeout(function () {
          if (FAM.connected || FAM.peer !== peer) return;
          FAM.status = 'error'; FAM.err = '그 코드의 아이 폰을 찾지 못했어요. 코드를 확인하거나 두 폰의 인터넷을 확인해 주세요.';
          famResetPeer(); renderFamily();
        }, 14000);
      });
      peer.on('error', function (err) {
        if (FAM.peer !== peer) return;
        var type = err && err.type; clearTimeout(FAM.joinTimer);
        if (type === 'peer-unavailable') FAM.err = '그 코드의 아이 폰을 찾지 못했어요. 코드를 다시 확인해 주세요.';
        else if (type === 'network' || type === 'server-error' || type === 'socket-error' || type === 'disconnected') FAM.err = '연결 서비스에 닿지 못했어요. 인터넷 연결을 확인해 주세요.';
        else if (type === 'webrtc' || type === 'negotiation') FAM.err = '아이 폰과 직접 연결하지 못했어요. 두 폰의 인터넷을 확인해 주세요.';
        else FAM.err = '연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.';
        FAM.status = 'error'; famResetPeer(); renderFamily();
      });
    });
  }
  function famWire(conn) {
    var opened = false;
    function onOpen() {
      if (opened) return; opened = true;
      clearTimeout(FAM.joinTimer);
      FAM.connected = true; FAM.status = 'connected'; FAM.err = '';
      if (FAM.role === 'kid') { famSendSnap(true); toast('👩 엄마·아빠 폰이 연결됐어요!', null, null, 2600); }
      else { FAM.preview = false; saveFam(); famSend({ t: 'hello', role: 'parent' }); toast('아이 폰과 연결됐어요! 🟢', null, null, 2600); }
      renderTab();
    }
    conn.on('open', onOpen);
    if (conn.open) setTimeout(onOpen, 0);
    conn.on('data', function (msg) { famOnData(msg); });
    conn.on('close', function () {
      if (FAM.conn !== conn) return;
      FAM.conn = null; FAM.connected = false;
      if (FAM.role === 'kid') { FAM.status = FAM.peer ? 'waiting' : 'idle'; toast('엄마·아빠 폰 연결이 끊겼어요. 다시 기다릴게요.', null, null, 2600); }
      else { FAM.status = 'idle'; FAM.err = '연결이 끊겼어요. 같은 코드로 다시 연결해 주세요.'; }
      if (S.tab === 'family') renderFamily(); else renderTabbar();
    });
    conn.on('error', function () {});
  }
  function famSend(obj) { try { if (FAM.conn && FAM.conn.open) { FAM.conn.send(obj); return true; } } catch (e) {} return false; }
  function famSendSnap() {
    if (FAM.role !== 'kid' || !FAM.conn || !FAM.conn.open) return;
    famSend(buildSnap());
  }
  function famSnapSoon() {
    if (FAM.role !== 'kid' || !FAM.connected) return;
    if (FAM.snapTimer) return;
    FAM.snapTimer = setTimeout(function () { FAM.snapTimer = 0; famSendSnap(); }, 120);
  }
  function sanitizeSched(arr) {
    var out = [];
    (arr || []).forEach(function (b) {
      if (!b || typeof b !== 'object') return;
      var stt = +b.start, du = +b.dur;
      if (!isFinite(stt) || !isFinite(du)) return;
      out.push({ id: String(b.id || uid('r')), start: clamp(Math.round(stt), 0, 1439), dur: clamp(Math.round(du), 5, 1440),
        title: String(b.title || '새 블록').slice(0, 60), tag: TAG_MAP[b.tag] ? b.tag : '생활',
        link: /^https?:\/\//i.test(String(b.link || '')) ? String(b.link).slice(0, 300) : '', memo: String(b.memo || '').slice(0, 120), fixed: !!b.fixed });
    });
    return out;
  }
  function famOnData(msg) {
    if (!msg || typeof msg !== 'object') return;
    if (FAM.role === 'kid') {
      if (msg.t === 'hello' || msg.t === 'req') { famSendSnap(); return; }
      if (msg.t === 'edit' && msg.mode && Array.isArray(msg.sched) && MODE_MAP[msg.mode]) {
        var clean = sanitizeSched(msg.sched);
        var beforeFam = scheduleSnapshotForUndo(msg.mode);
        if (!saveSched(msg.mode, clean)) { notifySaveFail('엄마·아빠가 보낸 시간표를 저장하지'); famSendSnap(); return; }
        pushUndo('엄마가 시간표를 바꿨어요', msg.mode, beforeFam);
        if (msg.mode === S.mode) renderTab();
        undoToast('👩 엄마·아빠가 시간표를 바꿨어요');
        famSendSnap();
        return;
      }
      if (msg.t === 'say') {
        var text = String(msg.text || '').slice(0, 200); if (!text) return;
        var toneId = TONE_MAP[msg.tone] ? msg.tone : settings.tone;
        showAlarmBanner({ emoji: '👩', kicker: '엄마·아빠가 보낸 한마디', text: text, ms: 16000 });
        ensureAudio(); beep(1); vibrate([150, 80, 150]); speak(text, toneId, null);
        window.__hbLastParentSay = { text: text, at: Date.now() };
        return;
      }
      return;
    }
    if (msg.t === 'snap' && msg.scheds) {
      adoptRemoteSets(msg.sets);
      FAM.mirror = msg;
      FAM.clockOffset = (msg.now || Date.now()) - Date.now();
      if (!FAM.viewMode || !MODE_MAP[FAM.viewMode]) FAM.viewMode = msg.activeMode || 'homeschool';
      FAM.sig = snapSig(msg);
      if (S.tab === 'family') renderFamily(); else renderTabbar();
    }
  }
  function snapSig(s) {
    var t = s.timer || {};
    return JSON.stringify([s.activeMode, s.scheds, s.log, t.blockId, t.running, t.endAt, t.total, t.remaining, s.settings, s.sets]);
  }
  function parentMirrorSig(s) { return s ? snapSig(s) : ''; }

  /* ---------- 가족 탭 화면 ---------- */
  function codeDigitsHTML(code) {
    var c = String(code || '');
    var h = '<div class="code-row" id="codeRow">';
    for (var i = 0; i < 6; i++) h += '<span class="code-digit' + (c[i] ? ' filled' : '') + '">' + (c[i] || '·') + '</span>';
    return h + '</div>';
  }
  function famSegHTML() {
    return '<div class="fam-seg" role="tablist" aria-label="이 기기의 역할">' +
      '<button data-fam-role="kid" class="' + (FAM.role === 'kid' ? 'active' : '') + '">🏠 아이 폰</button>' +
      '<button data-fam-role="parent" class="' + (FAM.role === 'parent' ? 'active' : '') + '">👩 엄마·아빠 폰</button></div>';
  }
  function renderFamily() {
    var panel = $('#panel-family'); if (!panel) return;
    var keepSay = $('#pSayInput') ? $('#pSayInput').value : '';
    var html = '<div class="fam-wrap">' + famSegHTML();
    if (FAM.role === 'kid') html += kidPanelHTML();
    else {
      if (FAM.connected && FAM.mirror) html += parentDashboardHTML(FAM.mirror, true);
      else if (FAM.status === 'connecting') html += '<div class="fam-card card"><div class="fam-status wait"><i class="dot"></i>아이 폰에 연결하는 중…</div><p class="fam-desc">6자리 가족 코드 <b>' + esc(FAM.code) + '</b>로 연결하고 있어요.</p></div>';
      else if (FAM.status === 'error') html += parentSetupHTML(FAM.err);
      else if (FAM.preview) html += parentDashboardHTML(buildSnap(), false);
      else html += parentSetupHTML('');
    }
    html += '</div>';
    panel.innerHTML = html;
    restoreFamilyInputs(keepSay);
    bindFamily(panel);
  }
  function restoreFamilyInputs(keepSay) {
    if (keepSay && $('#pSayInput')) $('#pSayInput').value = keepSay;
    var ci = $('#famCodeInput'); if (ci && !ci.value && FAM.code && !FAM.connected && FAM.role === 'parent') ci.value = FAM.code;
  }
  function kidPanelHTML() {
    var h = '';
    if (FAM.connected) {
      h += '<div class="fam-card card">' +
        '<div class="fam-status ok"><i class="dot"></i>엄마·아빠 폰과 연결됐어요</div>' +
        '<h2 class="fam-title">가족 초대 코드</h2>' + codeDigitsHTML(FAM.code) +
        '<p class="fam-desc">엄마·아빠 폰에서 시간표를 바꾸거나 한마디를 보내면 <b>여기에 바로</b> 나타나고 말해 줘요.</p>' +
        '<div class="fam-btns"><button class="btn btn-danger-soft" id="famHostStop">연결 끊기</button></div>' +
        '<button class="btn btn-soft btn-block" id="famPreviewBtn">같은 폰에서 엄마 화면 미리 보기 ›</button>' +
        '<p class="privacy-note">🔒 로그인·회원가입 없음 · 서버에 저장하는 개인정보 0 · 두 폰 사이 직접(P2P) 연결만 사용해요.</p></div>';
    } else if (FAM.status === 'waiting' || FAM.status === 'connecting') {
      h += '<div class="fam-card card">' +
        '<div class="fam-status wait"><i class="dot"></i>' + (FAM.status === 'connecting' ? '가족 코드를 만드는 중…' : '엄마·아빠 폰이 코드를 입력하길 기다리는 중…') + '</div>' +
        '<h2 class="fam-title">가족 초대 코드</h2>' + codeDigitsHTML(FAM.code) +
        '<p class="fam-desc">엄마·아빠 폰에서 <b>가족</b> 탭을 열고 <b>👩 엄마·아빠 폰</b>을 골라 이 6자리 코드를 입력하면 연결돼요.</p>' +
        '<div class="fam-btns"><button class="btn btn-ghost" id="famNewCode">새 코드</button><button class="btn btn-danger-soft" id="famHostStop">그만두기</button></div>' +
        '<p class="privacy-note">🔒 코드는 이 기기에서만 만든 임시 연결 번호예요. 개인정보는 어디에도 저장되지 않아요.</p></div>';
    } else if (FAM.status === 'error') {
      h += '<div class="fam-card card">' +
        '<div class="fam-status err"><i class="dot"></i>' + esc(FAM.err || '연결하지 못했어요') + '</div>' +
        '<p class="fam-desc">두 폰 모두 인터넷(와이파이·데이터)이 켜져 있는지 확인하고 다시 시도해 주세요.</p>' +
        '<div class="fam-btns"><button class="btn btn-primary" id="famHostStart">다시 시도</button></div></div>';
    } else {
      h += '<div class="fam-card card">' +
        '<div class="fam-illus">🏠 ⇄ 👩</div>' +
        '<h2 class="fam-title">엄마·아빠 폰과 이어서 함께 써요</h2>' +
        '<p class="fam-desc">6자리 <b>가족 초대 코드</b> 하나면 로그인 없이 연결돼요. 엄마·아빠 폰에서 아이의 <b>지금 블록·완료·별점</b>을 실시간으로 보고, <b>시간표를 고치거나 한마디</b>를 보낼 수 있어요.</p>' +
        '<div class="fam-steps">' +
          '<div class="fam-step"><i>1</i><span>아래 <b>가족 코드 만들기</b>를 눌러 6자리 코드를 만들어요.</span></div>' +
          '<div class="fam-step"><i>2</i><span>엄마·아빠 폰에서 같은 주소를 열고 <b>가족 → 엄마·아빠 폰</b>을 골라 코드를 입력해요.</span></div>' +
          '<div class="fam-step"><i>3</i><span>연결되면 시간표·완료·별점이 실시간으로 오가요.</span></div>' +
        '</div>' +
        '<button class="btn btn-primary btn-big btn-block" id="famHostStart">👨‍👩‍👧 가족 코드 만들기</button>' +
        '<button class="btn btn-soft btn-block" id="famPreviewBtn">같은 폰에서 엄마 화면 미리 보기 ›</button>' +
        '<p class="privacy-note">🔒 로그인·회원가입 없음 · 서버에 저장하는 개인정보 0 · 두 폰 사이 직접(P2P) 연결만 사용해요.</p></div>';
    }
    return h;
  }
  function parentSetupHTML(err) {
    return '<div class="fam-card card">' +
      (err ? '<div class="fam-status err"><i class="dot"></i>' + esc(err) + '</div>' : '') +
      '<div class="fam-illus">👩 ⇄ 🏠</div>' +
      '<h2 class="fam-title">아이 폰의 가족 코드를 입력하세요</h2>' +
      '<p class="fam-desc">아이 폰 <b>가족</b> 탭에 있는 6자리 숫자를 넣으면 바로 연결돼요.</p>' +
      '<div class="code-input-row"><input id="famCodeInput" class="code-input" inputmode="numeric" maxlength="6" placeholder="000000" aria-label="6자리 가족 코드" autocomplete="off"></div>' +
      '<button class="btn btn-primary btn-big btn-block" id="famJoinBtn">🔗 연결하기</button>' +
      '<div class="or-line"><span>또는</span></div>' +
      '<button class="btn btn-soft btn-block" id="famPreviewBtn">같은 폰의 기록으로 엄마 화면 미리 보기 ›</button>' +
      '<p class="privacy-note">🔒 로그인·회원가입 없음 · 서버 저장 0 · 직접(P2P) 연결만 사용해요.</p></div>';
  }
  function parentDashboardHTML(snap, remote) {
    var off = remote ? FAM.clockOffset : 0;
    var nowMs = Date.now() + off, dNow = new Date(nowMs), nm = nowMins(dNow);
    var actMode = snap.activeMode || 'homeschool';
    var viewMode = (FAM.viewMode && MODE_MAP[FAM.viewMode]) ? FAM.viewMode : actMode;
    var scheds = snap.scheds || {}, sched = scheds[viewMode] || [], actSched = scheds[actMode] || [];
    var actLog = snap.log || {};
    var log = (viewMode === actMode) ? actLog : {};
    var info = currentInfo(actSched, nm);
    var doneN = actSched.filter(function (b) { return !!actLog[b.id]; }).length;
    var starsArr = [], stickerN = 0;
    actSched.forEach(function (b) { var l = actLog[b.id]; if (l && l.stars) { starsArr.push(l.stars); stickerN++; } });
    var avg = starsArr.length ? (starsArr.reduce(function (a, b) { return a + b; }, 0) / starsArr.length) : 0;
    var tc = '#6C7B8A', title = '', subline = '', pct = 0, remainTxt = '', label = '';
    var hb = info.state === 'active' ? info.block : (info.block || null);
    if (info.state === 'active') {
      var tg = tagOf(info.block.tag); tc = tg.color; title = info.block.title; label = '지금 진행 중';
      subline = fmtHM(info.block.start) + ' – ' + fmtEnd(blockEnd(info.block)) + ' · ' + fmtDur(info.block.dur);
      pct = Math.round(info.elapsed / info.block.dur * 100);
      remainTxt = fmtDur(info.remaining) + ' 남음';
    } else if (info.state === 'gap' || info.state === 'before') {
      var tg2 = tagOf(info.block.tag); tc = tg2.color; title = info.block.title; label = info.state === 'gap' ? '☕ 여유 시간' : '🌅 시작 전';
      subline = fmtHM(info.block.start) + ' – ' + fmtEnd(blockEnd(info.block)) + ' · ' + fmtDur(info.block.dur);
      pct = 0; remainTxt = fmtDur(info.until) + ' 뒤 시작';
    } else { title = '오늘 일과를 마쳤어요'; label = '🌙 마무리'; subline = '내일 다시 시작해요'; }
    var timer = snap.timer, timerLine = '타이머는 아직 안 켰어요';
    var tRem = 0, tTotal = 1;
    if (timer && timer.mode === actMode) {
      tRem = timer.running ? Math.max(0, (timer.endAt - nowMs) / 1000) : Math.max(0, timer.remaining || 0);
      tTotal = Math.max(1, timer.total || 1);
      timerLine = timer.running ? ('타이머 진행 중 · ' + fmtLeft(tRem) + ' 남음') : (tRem < tTotal - 0.5 ? ('타이머 일시정지 · ' + fmtLeft(tRem) + ' 남음') : '타이머 준비됨');
    }
    var h = '<div class="p-review"><span>' + (remote ? '🟢 아이 폰과 <b>실시간 연결됨</b>' : '👀 같은 폰 미리보기 — 이 폰의 기록으로 보여요') + '</span>' +
      (remote ? '<button class="btn btn-ghost btn-sm" id="famParentLeave">연결 끊기</button>' : '<button class="btn btn-soft btn-sm" id="famBackKid">아이 화면으로 ›</button>') + '</div>';
    h += '<div class="p-hero" style="--tc:' + tc + '">' +
      '<div class="p-now-top"><span class="chip tag-chip" style="--tc:' + tc + '">' + label + '</span><span class="p-live"><i class="pulse-dot"></i>' + dateKo(dNow, true) + '</span></div>' +
      '<div class="p-now-title">' + esc(title) + '</div>' +
      '<div class="p-now-time" id="pSubline">' + subline + '</div>' +
      '<div class="p-prog"><i id="pProgFill" style="width:' + pct + '%"></i></div>' +
      '<div class="p-now-foot"><span id="pRemain">' + esc(remainTxt) + '</span><span id="pTimerLine">⏱ ' + esc(timerLine) + '</span></div>' +
      '<div class="p-now-foot"><span>다음 → <b>' + (info.next ? fmtHM(info.next.block.start) + ' ' + esc(info.next.block.title) : '없음') + '</b>' + nextWhenTxt(info.next) + '</span></div>' +
    '</div>';
    h += '<div class="p-stats">' +
      '<div class="p-stat"><b>' + doneN + ' / ' + actSched.length + '</b><small>오늘 완료</small></div>' +
      '<div class="p-stat"><b>' + (avg ? '⭐ ' + avg.toFixed(1) : '–') + '</b><small>별점 평균</small></div>' +
      '<div class="p-stat"><b>' + stickerN + '개</b><small>모은 스티커</small></div></div>';
    h += '<div class="sect-title">아이의 일과 고치기 <span>' + (remote ? '고치면 아이 폰에 바로 반영' : '미리보기 · 이 폰에 저장') + '</span></div>';
    h += '<div class="p-modes" id="pModes">' + MODES.map(function (m) {
      return '<button class="p-mode' + (m.id === viewMode ? ' active' : '') + '" data-pmode="' + m.id + '">' + m.emoji + ' ' + m.name + '</button>';
    }).join('') + '</div>';
    if (viewMode !== actMode) h += '<p class="p-note">아이는 지금 <b>' + MODE_MAP[actMode].name + '</b> 모드예요. 이 일과를 고치면 ' + MODE_MAP[viewMode].name + ' 모드에 저장돼요.</p>';
    h += '<div class="p-list" id="pList">';
    if (!sched.length) h += '<div class="empty card"><b>블록이 없어요</b><p>아래 ‘＋ 블록 추가’로 만들어 주세요.</p></div>';
    sched.forEach(function (b) {
      var tg = tagOf(b.tag), done = log[b.id], isNow = (viewMode === actMode) && coversNow(b, nm);
      h += '<button class="p-row' + (done ? ' done' : '') + (isNow ? ' now' : '') + '" data-pedit="' + esc(b.id) + '" style="--tc:' + tg.color + '">' +
        '<span class="p-time">' + fmtHM(b.start) + '<small>' + fmtDur(b.dur) + '</small></span>' +
        '<span class="p-main"><b>' + esc(b.title) + '</b><small>' + tg.emoji + ' ' + esc(b.tag) + (b.memo ? ' · ' + esc(b.memo) : '') + '</small></span>' +
        '<span class="p-status' + (done ? ' done' : (isNow ? ' now' : '')) + '">' + (done ? (done.stars ? (starsTxt(done.stars) + ' ' + STICKERS[done.stars - 1]) : '✓ 완료') : (isNow ? '지금 진행 중' : '예정')) + '</span></button>';
    });
    h += '</div>';
    h += '<div class="p-actions"><button class="btn btn-soft btn-sm" id="pAddBtn">＋ 블록 추가</button><button class="btn btn-soft btn-sm" id="pPresetBtn">🔥 추천 일과 ' + (remote ? '보내기' : '불러오기') + '</button></div>';
    h += '<div class="card say-card"><div class="say-title">💬 아이에게 한마디 보내기</div>' +
      '<div class="say-quick"><button class="btn btn-soft btn-sm" id="sayStartBtn">' + uiIco('play') + '<span>지금 시작 멘트</span></button><button class="btn btn-soft btn-sm" id="sayDoneBtn">' + uiIco('star') + '<span>칭찬 멘트</span></button></div>' +
      '<div class="say-input-row"><input class="f-input f-sm" id="pSayInput" maxlength="120" placeholder="예) 수학 개념 조금만 더 힘내자!" autocomplete="off"><button class="btn btn-primary" id="pSaySend">보내기</button></div>' +
      '<p class="privacy-note">보낸 한마디는 아이 폰에 큰 알림으로 뜨고 말투 목소리로 읽어 줘요.</p></div>';
    return h;
  }
  function bindFamily(panel) {
    $$('[data-fam-role]', panel).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var r = btn.dataset.famRole; if (r === FAM.role) return;
        if (FAM.role === 'kid' && (FAM.status === 'waiting' || FAM.status === 'connecting' || FAM.connected)) famResetPeer();
        if (FAM.role === 'parent') famResetPeer();
        FAM.role = r; FAM.status = 'idle'; FAM.err = ''; FAM.mirror = null; FAM.sig = '';
        if (r === 'kid') FAM.preview = false;
        saveFam(); renderFamily();
      });
    });
    var hs = $('#famHostStart', panel); if (hs) hs.addEventListener('click', function () { famHostStart(0); });
    var hx = $('#famHostStop', panel); if (hx) hx.addEventListener('click', function () { famHostStop(); toast('가족 연결을 끊었어요', null, null, 1800); });
    var nc = $('#famNewCode', panel); if (nc) nc.addEventListener('click', function () { famHostStart(0); });
    var pv = $('#famPreviewBtn', panel); if (pv) pv.addEventListener('click', function () {
      if (FAM.role === 'kid' && (FAM.connected || FAM.status === 'waiting' || FAM.status === 'connecting')) famResetPeer();
      FAM.role = 'parent'; FAM.preview = true; FAM.status = 'idle'; FAM.err = ''; FAM.mirror = null; saveFam(); renderFamily();
    });
    var bk = $('#famBackKid', panel); if (bk) bk.addEventListener('click', function () { FAM.role = 'kid'; FAM.preview = false; saveFam(); renderFamily(); });
    var pl = $('#famParentLeave', panel); if (pl) pl.addEventListener('click', function () { famResetPeer(); FAM.status = 'idle'; FAM.mirror = null; FAM.preview = false; saveFam(); renderFamily(); });
    var jb = $('#famJoinBtn', panel); if (jb) jb.addEventListener('click', function () { famJoin($('#famCodeInput', panel).value); });
    var ci = $('#famCodeInput', panel);
    if (ci) {
      ci.addEventListener('input', function () { ci.value = ci.value.replace(/\D/g, '').slice(0, 6); });
      ci.addEventListener('keydown', function (e) { if (e.key === 'Enter') famJoin(ci.value); });
    }
    // 부모 대시보드
    $$('#pModes [data-pmode]', panel).forEach(function (btn) {
      btn.addEventListener('click', function () { FAM.viewMode = btn.dataset.pmode; saveFam(); renderFamily(); });
    });
    var remote = FAM.role === 'parent' && FAM.connected && !!FAM.mirror;
    var ctx = remote ? 'parentRemote' : 'parentLocal';
    $$('#pList [data-pedit]', panel).forEach(function (row) {
      row.addEventListener('click', function () { openEditSheet({ mode: FAM.viewMode || S.mode, blockId: row.dataset.pedit, ctx: ctx }); });
    });
    var ab = $('#pAddBtn', panel); if (ab) ab.addEventListener('click', function () { openEditSheet({ mode: FAM.viewMode || S.mode, blockId: null, ctx: ctx }); });
    var pb = $('#pPresetBtn', panel); if (pb) pb.addEventListener('click', function () { openPresetSheet(ctx, FAM.viewMode || S.mode); });
    var snap = remote ? FAM.mirror : buildSnap();
    var actSched = (snap.scheds || {})[snap.activeMode] || [];
    var nm = nowMins(new Date(Date.now() + (remote ? FAM.clockOffset : 0)));
    var curInfo = currentInfo(actSched, nm);
    var curBlock = curInfo.block || actSched[0] || null;
    var cat = catForBlock(curBlock);
    var sendTone = activeTone(), sendTask = curBlock ? curBlock.title : undefined;
    function sendSay(text, stage) {
      text = String(text || '').trim(); if (!text) { toast('보낼 한마디를 적어 주세요', null, null, 1800); return; }
      if (remote) {
        var ok = famSend({ t: 'say', text: text, tone: settings.tone, stage: stage || 'custom' });
        toast(ok ? '💬 아이 폰에 한마디를 보냈어요' : '연결이 끊겨 보내지 못했어요', null, null, 2200);
      } else {
        showAlarmBanner({ emoji: '👩', kicker: '엄마·아빠가 보낸 한마디 (미리보기)', text: text, ms: 12000 });
        speak(text, sendTone.id, null); toast('미리보기 — 아이 폰에서는 이렇게 떠요', null, null, 2200);
      }
    }
    var ss = $('#sayStartBtn', panel); if (ss) ss.addEventListener('click', function () { sendSay(getPhrase(sendTone.id, cat, 'start', sendTask), 'start'); });
    var sd = $('#sayDoneBtn', panel); if (sd) sd.addEventListener('click', function () { sendSay(getPhrase(sendTone.id, cat, 'done', sendTask), 'done'); });
    var sb = $('#pSaySend', panel); if (sb) sb.addEventListener('click', function () { var inp = $('#pSayInput', panel); sendSay(inp.value, 'custom'); inp.value = ''; });
    var si = $('#pSayInput', panel); if (si) si.addEventListener('keydown', function (e) { if (e.key === 'Enter') { sendSay(si.value, 'custom'); si.value = ''; } });
  }
  function updateParentLive() {
    if (S.tab !== 'family' || FAM.role !== 'parent') return;
    var remote = FAM.connected && !!FAM.mirror;
    if (!remote && !FAM.preview) return;
    var snap = remote ? FAM.mirror : buildSnap();
    var nowMs = Date.now() + (remote ? FAM.clockOffset : 0), dNow = new Date(nowMs), nm = nowMins(dNow);
    var actSched = (snap.scheds || {})[snap.activeMode] || [];
    var info = currentInfo(actSched, nm);
    var remEl = $('#pRemain'), fill = $('#pProgFill'), tl = $('#pTimerLine');
    if (info.state === 'active') {
      if (remEl) remEl.textContent = fmtDur(info.remaining) + ' 남음';
      if (fill) fill.style.width = Math.round(info.elapsed / info.block.dur * 100) + '%';
    } else if ((info.state === 'gap' || info.state === 'before') && remEl) {
      remEl.textContent = fmtDur(info.until) + ' 뒤 시작';
    }
    var timer = snap.timer;
    if (tl && timer && timer.mode === snap.activeMode) {
      var tRem = timer.running ? Math.max(0, (timer.endAt - nowMs) / 1000) : Math.max(0, timer.remaining || 0);
      var tTotal = Math.max(1, timer.total || 1);
      tl.textContent = '⏱ ' + (timer.running ? ('타이머 진행 중 · ' + fmtLeft(tRem) + ' 남음') : (tRem < tTotal - 0.5 ? ('타이머 일시정지 · ' + fmtLeft(tRem) + ' 남음') : '타이머 준비됨'));
    }
  }

  /* ══════════════════════════ 대기화면(저전력 스탠드) ══════════════════════════ */
  var wakeLockObj = null, standShiftTimer = 0;
  function wakeSupported() { return ('wakeLock' in navigator) && navigator.wakeLock && typeof navigator.wakeLock.request === 'function'; }
  function updateWakeBtn() {
    var btn = $('#standWakeBtn');
    var sup = wakeSupported();
    if (btn) {
      if (!sup) {
        // v8: 화면 유지(Screen Wake Lock)를 지원하지 않는 환경(피클 미니앱 WebView 등)에서는 버튼·안내를 모두 숨긴다
        btn.style.display = 'none';
        btn.textContent = '';
      } else {
        btn.style.display = '';
        if (wakeLockObj) btn.textContent = '🔆 화면 켜짐 유지 중 ✓';
        else if (S.wakeWanted === 'denied') btn.textContent = '🔆 권한 거부됨 · 다시 시도';
        else btn.textContent = '🔆 화면 켜짐 유지';
        btn.classList.toggle('on', !!wakeLockObj);
      }
    }
    var f = $('#standFoot');
    if (f) {
      var base = UI.standTheme === 'black' ? '저전력 검정' : '밝은 낮';
      var msg = sup ? (wakeLockObj ? '화면 켜짐 유지 중' : '화면 유지 버튼으로 꺼짐 방지') : '';
      f.textContent = base + (msg ? ' · ' + msg : '') + ' · 1분마다 1~3px 번인 방지';
    }
  }
  function toggleWakeLock() {
    if (!wakeSupported()) { S.wakeWanted = 'unsupported'; updateWakeBtn(); toast('이 환경에서는 화면 켜짐 유지(Screen Wake Lock)를 쓸 수 없어요', null, null, 2800); return; }
    if (wakeLockObj) { S.wakeWanted = false; try { wakeLockObj.release(); } catch (e) {} wakeLockObj = null; updateWakeBtn(); toast('화면 유지 해제', null, null, 1600); return; }
    S.wakeWanted = true;
    navigator.wakeLock.request('screen').then(function (lock) {
      wakeLockObj = lock; S.wakeWanted = true;
      try { lock.addEventListener('release', function () { if (wakeLockObj === lock) wakeLockObj = null; updateWakeBtn(); }); } catch (e) {}
      updateWakeBtn(); toast('🔆 화면 켜짐 유지 시작! 거치대에 두고 편하게 써요', null, null, 2400);
    }).catch(function (err) {
      wakeLockObj = null; S.wakeWanted = 'denied'; updateWakeBtn();
      window.__hbWakeError = (err && (err.name || String(err))) || 'denied';
      toast('화면 유지 권한을 얻지 못했어요. 잠깐 뒤 다시 누르거나 기기의 화면 자동 꺼짐 시간을 길게 바꿔 주세요', null, null, 3400);
    });
  }
  function tryWakeLockIfWanted() {
    if (S.wakeWanted === true && !wakeLockObj && wakeSupported() && document.visibilityState === 'visible') {
      navigator.wakeLock.request('screen').then(function (lock) {
        wakeLockObj = lock;
        try { lock.addEventListener('release', function () { if (wakeLockObj === lock) wakeLockObj = null; updateWakeBtn(); }); } catch (e) {}
        updateWakeBtn();
      }).catch(function () {});
    }
  }
  function applyStandShift(reset) {
    var el = $('#standShift'); if (!el) return;
    var dx = 0, dy = 0;
    if (!reset) { dx = Math.round((Math.random() * 2 - 1) * 3); dy = Math.round((Math.random() * 2 - 1) * 3); if (!dx && !dy) dx = 2; }
    el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
    window.__hbStandShift = { x: dx, y: dy, at: Date.now() };
  }
  function renderStand() {
    var panel = $('#panel-stand'); if (!panel) return;
    var theme = UI.standTheme;
    var sup = wakeSupported();
    panel.innerHTML = '<div class="stand-wrap"><div class="stand" data-theme="' + theme + '" id="standRoot">' +
      '<div class="stand-shift" id="standShift">' +
        '<div class="stand-top"><span class="st-setb" id="standSetBadge"></span>' +
          '<div class="stand-topbtns"><button class="st-chip st-close" id="standCloseBtn" aria-label="대기화면 닫고 돌아가기">✕ 닫기</button>' +
          '<button class="st-chip" id="standThemeBtn">' + (theme === 'black' ? '☀️ 밝은 낮' : '🌙 저전력 검정') + '</button>' +
          (sup ? '<button class="st-chip" id="standWakeBtn">🔆 화면 켜짐 유지</button>' : '') + '</div></div>' +
        '<div class="stand-date" id="standDate"></div>' +
        '<div class="stand-clockrow"><div class="stand-clock" id="standClock">--:--</div>' +
          '<button type="button" class="stand-tt" id="standTimerBtn" aria-label="타이머 크게 보기"><svg viewBox="0 0 120 120" aria-hidden="true">' +
            '<circle class="st-tt-track" cx="60" cy="60" r="50"/><circle class="st-tt-fill" id="standTtRing" cx="60" cy="60" r="50" stroke-dasharray="314.16" stroke-dashoffset="0"/>' +
          '</svg><span class="st-tt-txt"><b id="standTtTime">--:--</b><small id="standTtLbl">남음</small><em class="st-tt-badge" id="standTtBadge" hidden>보정</em></span></button></div>' +
        '<div class="stand-subrow"><div class="stand-ampm" id="standAmpm"></div><button type="button" class="st-fmt" id="standTimeFmtBtn" aria-label="시간 표시 방식 바꾸기">' + (UI.timeFmt === '12' ? '오전·오후' : '24시') + '</button></div>' +
        '<div class="stand-prev" id="standPrev"></div>' +
        '<div class="stand-now" id="standNow"></div>' +
        '<div class="stand-nextrow stand-next" id="standNext"></div>' +
        '<div class="stand-ctrl"><button class="st-btn st-primary" id="stStart">' + timerMainBtnHTML(timerView()) + '</button><button class="st-btn" id="stPlus">' + uiIco('plus') + '<span>5분</span></button><button class="st-btn st-done" id="stDone">' + uiIco('check') + '<span>완료!</span></button></div>' +
        '<div class="st-footnote" id="standFoot"></div>' +
      '</div></div></div>';
    $('#standThemeBtn').addEventListener('click', function () {
      UI.standTheme = UI.standTheme === 'black' ? 'day' : 'black'; store.set(K.ui, UI);
      document.body.classList.toggle('stand-black', S.tab === 'stand' && UI.standTheme === 'black');
      renderStand(); toast(UI.standTheme === 'black' ? '🌙 저전력 검정 테마' : '☀️ 밝은 낮 테마', null, null, 1600);
    });
    var scb = $('#standCloseBtn');
    if (scb) scb.addEventListener('click', function () { switchTab(S.standReturn || 'schedule'); });
    var wb = $('#standWakeBtn'); if (wb) wb.addEventListener('click', toggleWakeLock);
    var tfb = $('#standTimeFmtBtn');
    if (tfb) tfb.addEventListener('click', function () {
      UI.timeFmt = UI.timeFmt === '12' ? '24' : '12';
      if (!store.set(K.ui, UI)) notifySaveFail('시간 표시 설정을 저장하지');
      updateTopClock(); updateStandUI();
      toast(UI.timeFmt === '12' ? '🕐 시간 표시: 오전·오후 (12시간)' : '🕐 시간 표시: 24시간', null, null, 1800);
    });
    var tmb = $('#standTimerBtn'); if (tmb) tmb.addEventListener('click', function () { openTimerPopup(); });
    $('#stStart').addEventListener('click', function () {
      var v = timerView(); if (!v) return;
      timerCmd(timerMainCmd(v), v.block.id); updateStandUI(); updateTopTimer();
    });
    $('#stPlus').addEventListener('click', function () {
      var v = timerView(); if (!v) return;
      timerCmd('plus5', v.block.id); updateStandUI(); updateTopTimer();
    });
    $('#stDone').addEventListener('click', function () {
      var sched = getSched(S.mode), nm = nowMins(), i = activeIndex(sched, nm);
      if (i < 0) { toast('지금 진행 중인 블록이 없어요', null, null, 1800); return; }
      onCheckTap(sched[i].id, true);
    });
    applyStandShift(true);
    updateStandUI();
    if (!standShiftTimer) standShiftTimer = setInterval(function () { if (S.tab === 'stand') applyStandShift(false); }, 60000);
  }
  function activeOrNextBlock() {
    var sched = getSched(S.mode); if (!sched.length) return null;
    var nm = nowMins(), i = activeIndex(sched, nm);
    if (i >= 0) return sched[i];
    return pickDefaultBlock(sched, nm);
  }
  var STAND_TT_C = 2 * Math.PI * 50;
  function updateStandTimer(sched, info, ct) {
    var ring = $('#standTtRing'), tt = $('#standTtTime'), lb = $('#standTtLbl'), btn = $('#standTimerBtn'), bd = $('#standTtBadge');
    if (!ring || !tt) return;
    var timeTxt = '--:--', lblTxt = '타이머', frac = 0, col = '', badge = false;
    var v = timerView();
    if (acPaused()) { timeTxt = '--:--'; lblTxt = '쉬는 날'; }
    else if (sched.length && v && v.block) {
      col = tagOf(v.block.tag).color;
      badge = v.mode === 'manual';
      if (v.mode === 'real') {
        if (v.active) { timeTxt = fmtLeft(v.remain); lblTxt = v.ended ? '종료' : '남음'; frac = clamp(v.frac, 0, 1); }
        else { timeTxt = fmtLeft(v.remain); lblTxt = '대기'; frac = 1; }
      } else {
        if (v.running) { timeTxt = fmtLeft(v.remain); lblTxt = '남음'; frac = clamp(v.frac, 0, 1); }
        else if (v.ended) { timeTxt = '00:00'; lblTxt = '종료'; frac = 0; }
        else if (v.idle) { timeTxt = fmtLeft(v.remain); lblTxt = '대기'; frac = 1; }
        else { timeTxt = fmtLeft(v.remain); lblTxt = '일시정지'; frac = clamp(v.frac, 0, 1); }
      }
    }
    tt.textContent = timeTxt; if (lb) lb.textContent = lblTxt;
    if (bd) bd.hidden = !badge;
    if (btn) { btn.style.setProperty('--tc', col || 'var(--st-accent)'); btn.setAttribute('aria-label', '타이머 크게 보기 — ' + (badge ? '보정 타이머 ' : '') + timeTxt + ' ' + lblTxt); }
    ring.setAttribute('stroke-dasharray', STAND_TT_C.toFixed(1));
    ring.setAttribute('stroke-dashoffset', (STAND_TT_C * (1 - clamp(frac, 0, 1))).toFixed(1));
  }
  function updateStandUI() {
    if (S.tab !== 'stand') return;
    var now = new Date(), nm = nowMins(now), hh = now.getHours();
    var dc = $('#standDate'); if (dc) dc.textContent = dateKo(now);
    var ck = $('#standClock'); var amp = $('#standAmpm');
    if (ck) {
      if (UI.timeFmt === '12') {
        var cp = clock12Parts(now);
        ck.className = 'stand-clock fmt12';
        ck.innerHTML = '<span class="ampm">' + cp.ap + '</span>' + cp.hm + '<span class="sec">:' + pad(now.getSeconds()) + '</span>';
        if (amp) amp.textContent = pad(hh) + ':' + pad(now.getMinutes());
      } else {
        ck.className = 'stand-clock';
        ck.innerHTML = pad(hh) + ':' + pad(now.getMinutes()) + '<span class="sec">:' + pad(now.getSeconds()) + '</span>';
        if (amp) amp.textContent = (hh < 12 ? '오전' : '오후') + ' ' + (hh % 12 || 12) + '시 ' + now.getMinutes() + '분';
      }
    }
    var tfb = $('#standTimeFmtBtn'); if (tfb) { tfb.textContent = UI.timeFmt === '12' ? '오전·오후' : '24시'; tfb.setAttribute('aria-label', '시간 표시 방식 바꾸기 — 지금 ' + (UI.timeFmt === '12' ? '오전·오후 12시간' : '24시간')); }
    var sbSet = $('#standSetBadge');
    if (sbSet) { var curSet = setById(S.mode); sbSet.textContent = curSet ? (curSet.emoji + ' ' + curSet.name) : ''; }
    var sched = getSched(S.mode);
    var box = $('#standNow'); if (!box) return;
    var prevEl = $('#standPrev'), nextEl = $('#standNext');
    var v = timerView();
    var info = currentInfo(sched, nm);
    if (acPaused()) {  // v13.4: 쉬는 날 — 대기화면도 쉼 표시
      box.style.setProperty('--tc', 'var(--brand)');
      box.innerHTML = '<div class="stand-nowtag"><span class="chip tag-chip" style="--tc:var(--brand)">🌴 쉬는 날</span></div>' +
        '<h2 class="stand-title">오늘은 푹 쉬어요</h2>' +
        '<div class="stand-time">' + esc(acPeriodText()) + '</div>' +
        '<div class="stand-subnote">스케줄 일시정지 중 — 알람·잔소리가 멈춰 있어요</div>';
      if (prevEl) prevEl.innerHTML = ''; if (nextEl) nextEl.innerHTML = '';
      ['stStart', 'stPlus', 'stDone'].forEach(function (id) { var e = document.getElementById(id); if (e) e.disabled = true; });
      var sbp = $('#stStart'); if (sbp) sbp.innerHTML = '<span>쉬는 날</span>';
      updateStandTimer(sched, info, v);
      updateWakeBtn();
      return;
    }
    var tActive = false, remSec = 0, totalSec = 1, pct = 0, label = '', title = '', tline = '';
    var prevBlock = null, nextBlock = null, nextWhen = '', alsoTxt = '';
    if (!sched.length) {
      box.innerHTML = '<div class="stand-empty">아직 블록이 없어요<br><small>편집 탭에서 추천 일과를 불러와 주세요</small></div>';
      if (prevEl) prevEl.innerHTML = ''; if (nextEl) nextEl.innerHTML = '';
      var sb0 = $('#stStart'); if (sb0) sb0.innerHTML = timerMainBtnHTML(v);
      updateStandTimer(sched, info, v);
      updateWakeBtn();
      return;
    }
    if (info.state === 'active') {
      var tg = tagOf(info.block.tag);
      title = info.block.title; tline = fmtHM(info.block.start) + ' – ' + fmtEnd(blockEnd(info.block)) + ' · ' + fmtDur(info.block.dur);
      label = '지금 · ' + tg.emoji + ' ' + tg.name;
      // 원래 시간: 일정의 실제 남은 시간/경과 비율. 내 타이머: 보정한 타이머 기준.
      var usedTimer = v && v.mode === 'manual' && v.block.id === info.block.id;
      if (usedTimer) { tActive = true; remSec = v.remain; totalSec = Math.max(1, v.total); pct = Math.round((1 - clamp(v.remain / totalSec, 0, 1)) * 100); label = '⏱ 보정 타이머 · ' + tg.emoji + ' ' + tg.name; }
      else { remSec = info.remaining * 60; totalSec = Math.max(1, info.block.dur * 60); pct = Math.round(info.elapsed / info.block.dur * 100); }
      box.style.setProperty('--tc', tg.color);
      if (info.index > 0) prevBlock = sched[info.index - 1];
      if (info.next) { nextBlock = info.next.block; nextWhen = nextWhenTxt(info.next); }
      if (info.actives && info.actives.length > 1) alsoTxt = info.actives.slice(1).map(function (x) { return esc(x.title); }).join(', ');
      box.innerHTML = '<div class="stand-nowtag"><span class="chip tag-chip" style="--tc:' + tg.color + '">' + esc(label) + '</span></div>' +
        '<h2 class="stand-title">' + esc(title) + '</h2>' +
        '<div class="stand-time">' + tline + '</div>' +
        '<div class="stand-prog"><div class="stand-bar"><i id="standBarFill" style="width:' + pct + '%"></i></div>' +
        '<div class="stand-remainrow"><div class="stand-remain" id="standRemain">' + fmtLeftKo(remSec) + '<small>남았어요</small></div><div class="stand-pct">' + pct + '%</div></div></div>';
    } else if (info.state === 'gap' || info.state === 'before') {
      var ntb = info.block, ntg = tagOf(ntb.tag);
      box.style.setProperty('--tc', ntg.color);
      var untilSec = info.until * 60;
      var p2 = Math.round((1 - clamp(info.until / 30, 0, 1)) * 100);
      if (info.index > 0) prevBlock = sched[info.index - 1];
      var nx2 = nextOf(sched, info.index, nm);
      if (nx2) { nextBlock = nx2.block; nextWhen = nextWhenTxt(nx2); }
      box.innerHTML = '<div class="stand-nowtag"><span class="chip tag-chip" style="--tc:' + ntg.color + '">' + (info.state === 'gap' ? '☕ 여유 시간' : '🌅 오늘 일과 전') + ' · 다음 블록</span></div>' +
        '<h2 class="stand-title">' + esc(ntb.title) + '</h2>' +
        '<div class="stand-time">' + fmtHM(ntb.start) + ' – ' + fmtEnd(blockEnd(ntb)) + ' · ' + fmtDur(ntb.dur) + '</div>' +
        '<div class="stand-prog"><div class="stand-bar"><i id="standBarFill" style="width:' + p2 + '%"></i></div>' +
        '<div class="stand-remainrow"><div class="stand-remain" id="standRemain">' + fmtLeftKo(untilSec) + '<small>뒤 시작해요</small></div><div class="stand-pct">' + info.until + '분</div></div></div>';
    } else {
      box.style.removeProperty('--tc');
      var dws = (info.next && info.next.tomorrow) ? '내일' : '오늘';
      prevBlock = sched[sched.length - 1];
      nextBlock = sched[0]; nextWhen = ' ' + dws;
      box.innerHTML = '<div class="stand-nowtag"><span class="chip">🌙 오늘 일과 끝</span></div><h2 class="stand-title">오늘 하루 수고했어요!</h2>' +
        '<div class="stand-time">' + dws + ' ' + fmtHM(sched[0].start) + ' ' + esc(sched[0].title) + '</div>' +
        '<div class="stand-subnote">' + (dws === '내일' ? '푹 쉬고 내일 다시 만나요' : '곧 다시 시작해요') + '</div>';
    }
    if (prevEl) prevEl.innerHTML = prevBlock ? ('<span class="st-line">이전 · <b>' + fmtHM(prevBlock.start) + '–' + fmtEnd(blockEnd(prevBlock)) + '</b> ' + esc(prevBlock.title) + '</span>') : '';
    if (nextEl) {
      if (info.state === 'done' && nextBlock) {
        nextEl.innerHTML = '<span class="st-line">다음 · <b>' + esc(nextWhen.trim()) + ' ' + fmtHM(nextBlock.start) + '</b> ' + esc(nextBlock.title) + '</span>';
      } else if (nextBlock) {
        nextEl.innerHTML = '<span class="st-line">다음 · <b>' + fmtHM(nextBlock.start) + '</b> ' + esc(nextBlock.title) + esc(nextWhen) + '</span>' + (alsoTxt ? '<span class="st-also">함께 · ' + alsoTxt + '</span>' : '');
      } else nextEl.innerHTML = '<span class="st-line">다음 · 오늘 일과는 여기까지예요</span>';
    }
    var sb = $('#stStart');
    if (sb) sb.innerHTML = timerMainBtnHTML(v);
    updateStandTimer(sched, info, v);
    updateWakeBtn();
  }

  /* ══════════════════════════ 전역 틱 · 초기화 ══════════════════════════ */
  var lastMinute = -1, lastActiveKey = '', lastDateKey = '';
  function activeKeyOf(sched, nm) {
    var ids = [];
    for (var i = 0; i < sched.length; i++) if (coversNow(sched[i], nm)) ids.push(sched[i].id);
    if (!ids.length) {
      var info = currentInfo(sched, nm);
      if (info.block && info.index != null && (info.state === 'gap' || info.state === 'before')) ids.push('next:' + sched[info.index].id);
    }
    return ids.join(',');
  }
  function applyRuleMode(now, force) {
    var rr = ruleForDate(now || new Date());
    if (!rr.setId) return false;
    if (!force && S.modeSource === 'manual' && S.mode !== rr.setId) return false;  // 사용자가 직접 고른 세트는 존중
    if (S.mode === rr.setId && S.modeSource === rr.source) return false;
    S.mode = rr.setId; UI.mode = rr.setId; S.modeSource = rr.source; saveUI();
    pendingCenter = 'auto';
    renderHeader();
    if (S.tab === 'schedule') renderSchedule();
    else if (S.tab === 'timer') renderTimer();
    else if (S.tab === 'edit') renderEdit();
    famSnapSoon();
    return true;
  }
  function tickUI() {
    var now = new Date(), nm = nowMins(now);
    actlSyncExpiry();
    updateTopClock(now);
    updateTopTimer();
    if (S.tab === 'schedule') { updateSpotlightLive(); updateSummaryLive(); }
    else if (S.tab === 'timer') { updateTimerUI(); }
    else if (S.tab === 'stand') { updateStandUI(); }
    else if (S.tab === 'family') { updateParentLive(); }
    if (isModalOpen('timerpop') && S.tab !== 'timer') updateTimerUI();
    var dk = dateKey(now);
    if (dk !== lastDateKey) {
      lastDateKey = dk;
      var dcEl = $('#dateChip'); if (dcEl) dcEl.textContent = dateKo(now, true);
      var cnEl = $('#calDateNum'); if (cnEl) cnEl.textContent = String(now.getDate());
      if (acPaused()) markPausedDate(dk);
      // 자정이 지나 날짜가 바뀌면 새 날짜의 규칙(날짜 예약 > 요일 배정)을 다시 적용한다
      applyRuleMode(now, true);
    }
    if (nm !== lastMinute) {
      lastMinute = nm;
      var sched = getSched(S.mode);
      var key = S.mode + ':' + activeKeyOf(sched, nm) + ':' + dk;
      if (key !== lastActiveKey) {
        lastActiveKey = key;
        if (S.tab === 'schedule') {
          pendingCenter = 'smooth';  // 현재 일정이 바뀔 때만 새 카드로 부드럽게 이동
          renderSchedule();
        }
        else if (S.tab === 'stand') updateStandUI();
      } else if (S.tab === 'schedule') {
        // 오늘까지 체크리스트의 마감 지남 표시는 분이 바뀌면 바로 갱신한다(입력 중이면 방해하지 않음)
        var ae = document.activeElement;
        if (!ae || (ae.id !== 'todoInput' && ae.id !== 'todoAddDate')) {
          var needOverdue = false;
          $$('#todoList .todo-item').forEach(function (li) {
            var id = li.dataset.todo, el = document.getElementById('todoOverdue-' + id);
            var has = !!el;
            var it = null; getTodos(dk).forEach(function (x) { if (x.id === id) it = x; });
            var should = false;
            if (it && it.status === 'todo' && it.dueType === 'today' && it.dueTime) { var m = parseHM(it.dueTime); should = m != null && nm > m; }
            if (has !== should) needOverdue = true;
          });
          if (needOverdue) renderSchedule();
        }
      }
    }
    checkTimerDone();
    checkAlarms();
  }
  function reloadLocalSets() {
    SETS = loadSets(); syncModes();
    if (!MODE_MAP[S.mode]) { S.mode = SETS.length ? SETS[0].id : 'homeschool'; S.modeSource = 'manual'; }
    renderHeader();
    if (S.tab === 'schedule') renderSchedule(); else renderTab();
  }
  // 다른 탭(또는 다른 창)이 저장소를 바꾸면 이 탭 화면도 바로 맞춘다(HB-01)
  function onStorageSync(e) {
    if (!e || !e.key) return;
    if (e.key === K.timer) {
      updateTopTimer();
      if (S.tab === 'timer') renderTimer(); else if (S.tab === 'stand') updateStandUI();
      var topM = modalStack[modalStack.length - 1];
      if (topM && topM.id === 'timerpop') refreshModal();
      return;
    }
    if (e.key === K.sets || e.key === K.weekday || e.key === K.dateRules) {
      reloadLocalSets();
      var topS = modalStack[modalStack.length - 1];
      if (topS && topS.id === 'sets') refreshModal();
      return;
    }
    if (e.key === K.alarmControl) {
      ACTL = loadAlarmControl();
      paintAlarmQuickBtn();
      if (S.tab === 'schedule') renderSchedule();
      else if (S.tab === 'stand') renderStand();
      else if (S.tab === 'timer') renderTimer();
      return;
    }
    if (e.key === K.nagPack) { renderTab(); return; }
    if (e.key === K.customVoices || e.key === K.customVoice) { if (S.tab === 'nag') renderNag(); return; }
    if (e.key === K.settings) {
      try {
        var ns = JSON.parse(e.newValue || '{}');
        settings = Object.assign({ tone: 'coach', ripple: true, autoAlarm: true }, ns);
        if (!TONE_MAP[settings.tone]) settings.tone = 'coach';
        renderTab();
      } catch (err) {}
      return;
    }
    if (e.key.indexOf('hb:sched:v1:') === 0) {
      var m = e.key.slice('hb:sched:v1:'.length);
      if (S.tab === 'schedule' && m === S.mode) renderSchedule();
      else if (S.tab === 'timer' && m === S.mode) renderTimer();
      else if (S.tab === 'stand' && m === S.mode) updateStandUI();
      else if (S.tab === 'family') renderFamily();
      return;
    }
    if (e.key.indexOf('hb:todos:v1:') === 0) {
      if (S.tab === 'schedule') renderSchedule();
      return;
    }
    if (e.key === K.todosOpen) {
      if (S.tab === 'schedule') renderSchedule();
      return;
    }
    if (e.key.indexOf('hb:log:v1:') === 0) {
      var rest = e.key.slice('hb:log:v1:'.length);
      var lm = rest.slice(0, rest.lastIndexOf(':'));
      if (lm !== S.mode) return;
      if (S.tab === 'schedule') renderSchedule();
      else if (S.tab === 'stand') updateStandUI();
      else if (S.tab === 'family') renderFamily();
    }
  }
  function init() {
    if (actlExpired()) { ACTL.mode = 'normal'; ACTL.scope = 'manual'; ACTL.until = null; saveAlarmControl(); }
    renderHeader();
    document.body.classList.toggle('stand-black', S.tab === 'stand' && UI.standTheme === 'black');
    if (S.tab === 'schedule' && S.view === 'cards') pendingCenter = 'auto';
    renderTab();
    window.addEventListener('storage', onStorageSync);
    document.addEventListener('pointerdown', function once() { userGestured = true; ensureAudio(); document.removeEventListener('pointerdown', once); }, { passive: true, capture: true });
    document.addEventListener('keydown', function () { userGestured = true; }, { passive: true, capture: true });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && modalStack.length) popModal(); });
    $('#modalRoot').addEventListener('click', function (e) { if (e.target.closest('[data-mclose]')) popModal(); });
    var ttBtn = $('#topTimerBtn'); if (ttBtn) ttBtn.addEventListener('click', function () { openTimerPopup(); });
    var cb = $('#calOpenBtn'); if (cb) cb.addEventListener('click', openCalendarSheet);
    var sob = $('#standOpenBtn'); if (sob) sob.addEventListener('click', function () { switchTab('stand'); });
    var acb = $('#alarmQuickBtn'); if (acb) acb.addEventListener('click', openAlarmControlSheet);
    var nj = $('#nowJump'); if (nj) nj.addEventListener('click', function () { scheduleCenter('smooth'); setTimeout(updateJumpBtn, 420); });
    var scrollRaf = 0;
    window.addEventListener('scroll', function () {
      var h = $('#appHeader'); if (h) h.classList.toggle('scrolled', window.scrollY > 6);
      if (scrollRaf) return;
      scrollRaf = requestAnimationFrame(function () { scrollRaf = 0; updateJumpBtn(); });
    }, { passive: true });
    window.addEventListener('resize', function () { updateJumpBtn(); });
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') {
        tryWakeLockIfWanted();
        lastMinute = -1;
        applyRuleMode(new Date(), false);
      }
    });
    // 첫 화면을 이미 그렸으니, 첫 틱에서 불필요하게 다시 그려(막대 스크롤이 NOW로 튀지 않게) 기준값을 맞춰 둔다
    try {
      var n0 = new Date();
      lastMinute = nowMins(n0);
      lastDateKey = dateKey(n0);
      lastActiveKey = S.mode + ':' + activeKeyOf(getSched(S.mode), lastMinute) + ':' + lastDateKey;
    } catch (e) {}
    setInterval(tickUI, 1000);
    setInterval(function () { if (FAM.role === 'kid' && FAM.connected) famSendSnap(); }, 3000);
    var boot = $('#boot'); if (boot) boot.style.display = 'none';
    // v12: 백업 불러오기로 새로고침된 경우 복원 안내를 띄운다
    try {
      var rst = sget('hb:restored', null);
      if (rst) {
        try { sessionStorage.removeItem('hb:restored'); } catch (e0) {}
        setTimeout(function () { toast('📥 백업을 불러왔어요 · 저장값 ' + (rst.keys || 0) + '개 복원', null, null, 3600); }, 80);
      }
    } catch (e1) {}
    navSync();
    window.__hbReady = true;
  }

  /* ══════════════════════════ v8: 세트 · 요일 · 날짜 관리 시트 ══════════════════════════ */
  function saveSetsList(newSets) {
    if (!store.set(K.sets, { version: 1, sets: newSets })) { notifySaveFail('세트를 저장하지'); return false; }
    SETS = newSets.map(cloneSet); syncModes();
    return true;
  }
  function setsSummaryText(s) {
    var sched = getSched(s.id), tot = 0;
    sched.forEach(function (b) { tot += b.dur; });
    return sched.length + '블록 · ' + (tot ? fmtDur(tot) : '비어 있음');
  }
  function setUsageText(id) {
    var wr = getWeekdayRules(), dr = getDateRules();
    var days = [];
    [1, 2, 3, 4, 5, 6, 0].forEach(function (d) { if (wr[String(d)] === id) days.push(WK_SHORT[d]); });
    var dates = Object.keys(dr).filter(function (k) { return dr[k] === id; }).sort();
    var parts = [];
    if (days.length) parts.push(days.join('·') + '요일');
    if (dates.length) parts.push(dates.length + '개 날짜(' + dates.slice(0, 2).map(function (k) { return k.slice(5).replace('-', '/'); }).join(', ') + (dates.length > 2 ? '…' : '') + ')');
    return parts.join(' · ');
  }
  function createCustomSet(name, emoji, blocks) {
    var ns = { id: newSetId(), name: String(name || '').trim().slice(0, 24) || '새 세트', emoji: String(emoji || '🗂️').trim().slice(0, 4) || '🗂️', builtin: false };
    var nextSets = SETS.map(cloneSet).concat([ns]);
    if (!store.set(K.sets, { version: 1, sets: nextSets })) { notifySaveFail('세트를 저장하지'); return null; }
    SETS = nextSets.map(cloneSet); syncModes();
    if (!saveSched(ns.id, blocks ? blocks.map(function (b) { return Object.assign({}, b); }) : [])) {
      var back = nextSets.slice(0, -1);
      store.set(K.sets, { version: 1, sets: back });
      SETS = loadSets(); syncModes();
      notifySaveFail('세트를 저장하지');
      return null;
    }
    return ns;
  }
  function useSetAfterCreate(ns) {
    S.mode = ns.id; S.modeSource = 'manual'; UI.mode = ns.id; saveUI();
    pendingCenter = 'auto';
    renderHeader();
    if (S.tab === 'schedule') renderSchedule(); else renderTab();
    famSnapSoon();
  }
  function openSetsSheet(initialTab) {
    var st = {
      tab: initialTab || 'sets', editId: '', confirmDelId: '', err: '',
      newName: '', newEmoji: '🗂️', newFrom: '',
      calY: new Date().getFullYear(), calM: new Date().getMonth(),
      selDate: dateKey(new Date())
    };
    function setErr(m) { st.err = m || ''; }

    function tabSetsHTML() {
      var h = '';
      SETS.forEach(function (s) {
        var isCur = s.id === S.mode;
        var usage = setUsageText(s.id);
        h += '<div class="set-card' + (isCur ? ' active' : '') + '" data-setcard="' + esc(s.id) + '">' +
          '<div class="set-row"><span class="set-emoji">' + esc(s.emoji) + '</span><div class="set-name"><b>' + esc(s.name) + '</b><small>' + setsSummaryText(s) + (s.builtin ? ' · 기본 세트' : ' · 내가 만든 세트') + '</small>' + (usage ? '<small>📌 ' + esc(usage) + '</small>' : '') + '</div>' +
          (isCur ? '<span class="chip" style="background:var(--brand-soft);color:var(--brand-ink)">보는 중</span>' : '') + '</div>' +
          '<div class="set-btns">' +
            (isCur ? '' : '<button type="button" class="btn btn-ghost btn-sm" data-setview="' + esc(s.id) + '">이 세트 보기</button>') +
            '<button type="button" class="btn btn-ghost btn-sm" data-setedit="' + esc(s.id) + '">✏️ 이름·이모지</button>' +
            '<button type="button" class="btn btn-soft btn-sm" data-setdup="' + esc(s.id) + '">📋 복제</button>' +
            '<button type="button" class="btn btn-danger-soft btn-sm" data-setdel="' + esc(s.id) + '">🗑 삭제</button>' +
          '</div>';
        if (st.editId === s.id) {
          h += '<div class="set-edit"><input class="se-emoji" id="setEditEmoji" type="text" maxlength="4" value="' + esc(s.emoji) + '" aria-label="세트 이모지">' +
            '<input class="se-name" id="setEditName" type="text" maxlength="24" value="' + esc(s.name) + '" aria-label="세트 이름">' +
            '<button type="button" class="btn btn-primary btn-sm" data-seteditok="' + esc(s.id) + '">저장</button>' +
            '<button type="button" class="btn btn-ghost btn-sm" data-seteditcancel="1">취소</button></div>';
        }
        if (st.confirmDelId === s.id) {
          h += '<p class="p-note">정말 삭제할까요? <b>' + esc(s.name) + '</b> 세트에 연결된 요일·날짜 규칙도 함께 풀려요.</p>' +
            '<div class="set-btns"><button type="button" class="btn btn-danger-soft btn-sm" data-setdelok="' + esc(s.id) + '">정말 삭제</button>' +
            '<button type="button" class="btn btn-ghost btn-sm" data-setdelcancel="1">취소</button></div>';
        }
        h += '</div>';
      });
      h += '<div class="set-add-box"><b>＋ 새 세트 만들기</b>' +
        '<div class="set-add-row"><input class="se-emoji" id="newSetEmoji" type="text" maxlength="4" value="' + esc(st.newEmoji) + '" aria-label="새 세트 이모지">' +
        '<input id="newSetName" type="text" maxlength="24" placeholder="새 세트 이름 (예: 수요일 특별반)" value="' + esc(st.newName) + '" aria-label="새 세트 이름"></div>' +
        '<select id="newSetFrom" aria-label="새 세트 시작 방식"><option value="">빈 일과로 시작</option>' +
        SETS.map(function (s) { return '<option value="' + esc(s.id) + '"' + (st.newFrom === s.id ? ' selected' : '') + '>' + esc(s.emoji + ' ' + s.name) + ' 복사해서 시작</option>'; }).join('') + '</select>' +
        '<button type="button" class="btn btn-primary btn-block" id="newSetCreate" style="min-height:46px">새 세트 만들기</button></div>';
      return h;
    }
    function tabWeekdayHTML() {
      var wr = getWeekdayRules(); var today = new Date().getDay();
      function opts(cur, firstLabel) {
        return '<option value="">' + esc(firstLabel || '설정 안 함') + '</option>' + SETS.map(function (s) {
          return '<option value="' + esc(s.id) + '"' + (cur === s.id ? ' selected' : '') + '>' + esc(s.emoji + ' ' + s.name) + '</option>';
        }).join('');
      }
      var h = '<p class="sheet-sub">요일마다 열 세트를 정해 두면 그 요일에 앱을 열 때 자동으로 그 세트가 열려요. 날짜 예약이 있으면 날짜 예약이 먼저예요.</p><div class="weekday-list">';
      [1, 2, 3, 4, 5, 6, 0].forEach(function (d) {
        h += '<div class="wd-row' + (d === today ? ' today' : '') + '"><label for="wdSel' + d + '">' + WK_SHORT[d] + '요일' + (d === today ? ' · 오늘' : '') + '</label>' +
          '<select id="wdSel' + d + '" data-wd="' + d + '">' + opts(wr[String(d)] || '') + '</select></div>';
      });
      h += '</div><div class="bulk-title">한꺼번에 정하기</div><div class="weekday-list">' +
        '<div class="wd-row"><label for="wdBulkWeek">평일 일괄</label><select id="wdBulkWeek" data-wdbulk="week">' + opts('', '평일(월~금) 고르기…') + '</select></div>' +
        '<div class="wd-row"><label for="wdBulkEnd">주말 일괄</label><select id="wdBulkEnd" data-wdbulk="end">' + opts('', '주말(토·일) 고르기…') + '</select></div></div>';
      return h;
    }
    function tabDateHTML() {
      var dr = getDateRules();
      var y = st.calY, m = st.calM;
      var first = new Date(y, m, 1), startDow = first.getDay(), days = new Date(y, m + 1, 0).getDate();
      var todayK = dateKey(new Date());
      var h = '<div class="cal-box"><div class="cal-head"><b>' + y + '년 ' + (m + 1) + '월</b><div class="cal-nav"><button type="button" id="calPrev" aria-label="이전 달">‹</button><button type="button" id="calNext" aria-label="다음 달">›</button></div></div><div class="cal-grid">';
      ['일', '월', '화', '수', '목', '금', '토'].forEach(function (d) { h += '<span class="cal-dow">' + d + '</span>'; });
      for (var i = 0; i < startDow; i++) h += '<span class="cal-cell empty"></span>';
      for (var d = 1; d <= days; d++) {
        var k = y + '-' + pad(m + 1) + '-' + pad(d);
        var rs = dr[k] && setById(dr[k]) ? setById(dr[k]) : null;
        var cls = 'cal-cell' + (k === todayK ? ' today' : '') + (k === st.selDate ? ' sel' : '') + (rs ? ' reserved' : '');
        h += '<button type="button" class="' + cls + '" data-caldate="' + k + '" aria-label="' + (m + 1) + '월 ' + d + '일' + (rs ? ' · ' + esc(rs.name) + ' 예약' : '') + '"><span>' + d + '</span>' + (rs ? '<span class="cal-dot">' + esc(rs.emoji) + '</span>' : '') + '</button>';
      }
      h += '</div></div>';
      h += '<div class="date-pick-row"><label for="datePickInput">다른 날짜</label><input type="date" id="datePickInput" value="' + esc(st.selDate) + '"></div>';
      var sel = st.selDate, curRule = (dr[sel] && setById(dr[sel])) ? dr[sel] : '';
      var selDate = new Date(sel + 'T12:00:00');
      var wd = WK_SHORT[selDate.getDay()];
      h += '<div class="date-detail"><b>📅 ' + (selDate.getMonth() + 1) + '월 ' + selDate.getDate() + '일 (' + wd + ')' + (sel === todayK ? ' · 오늘' : '') + '</b>' +
        '<select id="dateSetSel" aria-label="이 날짜에 열 세트">' +
          '<option value="">예약 없음 (요일 규칙·직접 선택대로)</option>' +
          SETS.map(function (s) { return '<option value="' + esc(s.id) + '"' + (curRule === s.id ? ' selected' : '') + '>' + esc(s.emoji + ' ' + s.name) + ' 로 예약</option>'; }).join('') +
        '</select>' +
        '<div class="set-btns">' +
          '<button type="button" class="btn btn-soft btn-sm" id="dateMakeCopy">📋 이 날짜 전용 세트 만들기</button>' +
          '<button type="button" class="btn btn-ghost btn-sm" id="dateClear"' + (curRule ? '' : ' disabled') + '>예약 해제</button>' +
        '</div></div>';
      var keys = Object.keys(dr).filter(function (k) { return setById(dr[k]); }).sort();
      h += '<div class="bulk-title">예약된 날짜 ' + keys.length + '개</div>';
      if (!keys.length) h += '<p class="privacy-note">아직 날짜 예약이 없어요. 달력에서 날짜를 고르고 세트를 정해 보세요.</p>';
      keys.forEach(function (k) {
        var s = setById(dr[k]);
        h += '<div class="date-rule-item"><span>📅 ' + k.slice(5).replace('-', '월 ') + '일 · ' + esc(s.emoji + ' ' + s.name) + '</span><button type="button" class="btn btn-ghost btn-sm" data-datedel="' + k + '">해제</button></div>';
      });
      return h;
    }
    function doCreateFromForm(root) {
      var name = ($('#newSetName', root).value || '').trim();
      var emoji = ($('#newSetEmoji', root).value || '').trim() || '🗂️';
      var fromSel = $('#newSetFrom', root); var fromId = fromSel ? fromSel.value : '';
      if (!name) { setErr('새 세트 이름을 적어 주세요'); refreshModal(); return; }
      var blocks = (fromId && setById(fromId)) ? getSched(fromId) : [];
      var ns = createCustomSet(name, emoji, blocks);
      if (!ns) { setErr('저장 공간이 부족해 세트를 만들지 못했어요'); refreshModal(); return; }
      st.err = ''; st.newName = ''; st.newEmoji = '🗂️'; st.newFrom = '';
      popModal();
      useSetAfterCreate(ns);
      toast(ns.emoji + ' ' + ns.name + ' 세트를 만들었어요' + (fromId ? ' · ' + (setById(fromId) ? setById(fromId).name + ' 복사' : '복사') : ' · 빈 일과'), null, null, 2800);
    }
    function doDuplicateSet(id, root) {
      var base = setById(id); if (!base) return;
      var ns = createCustomSet(base.name + ' 복사', base.emoji, getSched(id));
      if (!ns) { setErr('저장 공간이 부족해 복제하지 못했어요'); refreshModal(); return; }
      popModal();
      useSetAfterCreate(ns);
      toast('📋 ' + base.name + ' 세트를 복제했어요 · ' + ns.emoji + ' ' + ns.name, null, null, 2600);
    }
    function doRenameSet(id, name, emoji) {
      name = String(name || '').trim().slice(0, 24);
      emoji = String(emoji || '').trim().slice(0, 4) || '🗂️';
      if (!name) { setErr('세트 이름을 적어 주세요'); refreshModal(); return; }
      var nextSets = SETS.map(function (s) { var c = cloneSet(s); if (c.id === id) { c.name = name; c.emoji = emoji; } return c; });
      if (!saveSetsList(nextSets)) { setErr('저장 공간이 부족해 이름을 바꾸지 못했어요'); refreshModal(); return; }
      st.editId = ''; setErr('');
      refreshModal(); renderHeader();
      if (S.tab === 'schedule') renderSchedule(); else renderTab();
      toast('세트 이름을 바꿨어요 · ' + emoji + ' ' + name, null, null, 2200);
      famSnapSoon();
    }
    function doDeleteSet(id) {
      if (SETS.length <= 1) { setErr('세트가 하나뿐이라 더 지울 수 없어요. 마지막 세트는 남겨 둬요'); refreshModal(); return; }
      var s = setById(id); if (!s) return;
      var nextSets = SETS.filter(function (x) { return x.id !== id; }).map(cloneSet);
      if (!saveSetsList(nextSets)) { setErr('저장 공간이 부족해 삭제하지 못했어요'); refreshModal(); return; }
      var wr = getWeekdayRules(), dr = getDateRules(), cleared = 0;
      Object.keys(wr).forEach(function (k) { if (wr[k] === id) { delete wr[k]; cleared++; } });
      Object.keys(dr).forEach(function (k) { if (dr[k] === id) { delete dr[k]; cleared++; } });
      if (cleared) { store.set(K.weekday, wr); store.set(K.dateRules, dr); }
      var t = getTimer(); if (t && t.mode === id) saveTimer(null);
      if (S.mode === id) {
        var rr = ruleForDate(new Date());
        S.mode = (rr.setId && setById(rr.setId)) ? rr.setId : SETS[0].id;
        S.modeSource = (rr.setId && S.mode === rr.setId) ? rr.source : 'manual';
        UI.mode = S.mode; saveUI();
      }
      pendingCenter = 'auto';
      st.confirmDelId = ''; st.editId = ''; setErr('');
      refreshModal(); renderHeader();
      if (S.tab === 'schedule') renderSchedule(); else renderTab();
      toast(s.emoji + ' ' + s.name + ' 세트를 삭제했어요' + (cleared ? (' · 연결됐던 규칙 ' + cleared + '개도 풀었어요') : ''), null, null, 2800);
      famSnapSoon();
    }
    function onWeekdayChange(d, val) {
      var wr = getWeekdayRules();
      if (val && setById(val)) wr[String(d)] = val; else delete wr[String(d)];
      if (!store.set(K.weekday, wr)) { notifySaveFail('요일 배정을 저장하지'); refreshModal(); return; }
      applyRuleMode(new Date(), true);
      setErr('');
      refreshModal();
      var s = val && setById(val) ? setById(val) : null;
      toast(WK_SHORT[d] + '요일 세트를 ' + (s ? (s.emoji + ' ' + s.name) : '설정 안 함') + '(으)로 정했어요', null, null, 2000);
      famSnapSoon();
    }
    function onBulk(which, val) {
      if (!val || !setById(val)) return;
      var wr = getWeekdayRules();
      (which === 'week' ? [1, 2, 3, 4, 5] : [6, 0]).forEach(function (d) { wr[String(d)] = val; });
      if (!store.set(K.weekday, wr)) { notifySaveFail('요일 배정을 저장하지'); refreshModal(); return; }
      applyRuleMode(new Date(), true);
      refreshModal();
      var s = setById(val);
      toast((which === 'week' ? '평일(월~금)' : '주말(토·일)') + ' 세트를 ' + s.emoji + ' ' + s.name + '(으)로 정했어요', null, null, 2200);
      famSnapSoon();
    }
    function onDateRuleChange(val) {
      var dr = getDateRules();
      if (val && setById(val)) dr[st.selDate] = val; else delete dr[st.selDate];
      if (!store.set(K.dateRules, dr)) { notifySaveFail('날짜 예약을 저장하지'); refreshModal(); return; }
      applyRuleMode(new Date(), true);
      setErr('');
      refreshModal();
      var s = val && setById(val) ? setById(val) : null;
      toast(s ? (st.selDate.slice(5).replace('-', '/') + ' → ' + s.emoji + ' ' + s.name + ' 예약했어요') : '날짜 예약을 해제했어요', null, null, 2200);
      famSnapSoon();
    }
    function onDateMakeCopy() {
      var dr = getDateRules();
      var baseId = (dr[st.selDate] && setById(dr[st.selDate])) ? dr[st.selDate] : S.mode;
      var base = setById(baseId);
      var sd = new Date(st.selDate + 'T12:00:00');
      var nm = (sd.getMonth() + 1) + '/' + sd.getDate() + ' 전용';
      var ns = createCustomSet(nm, '📅', getSched(baseId));
      if (!ns) { setErr('저장 공간이 부족해 만들지 못했어요'); refreshModal(); return; }
      dr = getDateRules(); dr[st.selDate] = ns.id;
      if (!store.set(K.dateRules, dr)) { notifySaveFail('날짜 예약을 저장하지'); refreshModal(); return; }
      applyRuleMode(new Date(), true);
      setErr('');
      refreshModal();
      toast('📅 ' + nm + ' 세트를 만들어 이 날짜에 예약했어요 · ' + (base ? base.emoji + ' ' + base.name : '') + ' 복사', null, null, 2800);
      famSnapSoon();
    }
    function render() {
      var rr = ruleForDate(new Date());
      var curSet = setById(S.mode);
      return '<div class="sheet-grip"></div><h2 class="sheet-title">⚙️ 세트·요일·날짜 관리</h2>' +
        '<p class="sheet-sub">지금 보는 세트 <b>' + esc(curSet ? curSet.emoji + ' ' + curSet.name : '') + '</b> · 규칙 <b>' + esc(ruleChipInfo(rr).text) + '</b></p>' +
        '<div class="set-tabs" role="tablist">' +
          '<button type="button" data-settab="sets" class="' + (st.tab === 'sets' ? 'active' : '') + '">🗂 세트 목록</button>' +
          '<button type="button" data-settab="weekday" class="' + (st.tab === 'weekday' ? 'active' : '') + '">📆 요일별</button>' +
          '<button type="button" data-settab="date" class="' + (st.tab === 'date' ? 'active' : '') + '">📌 날짜별</button>' +
        '</div>' +
        (st.tab === 'sets' ? tabSetsHTML() : (st.tab === 'weekday' ? tabWeekdayHTML() : tabDateHTML())) +
        '<div class="set-err" id="setErr" role="alert">' + esc(st.err) + '</div>' +
        '<button type="button" class="btn btn-ghost btn-block" id="openCatsFromSets" style="margin-top:8px">🏷️ 과목·종류 관리 (추가·이름·색·통계 포함)</button>' +
        '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:8px">닫기</button>';
    }
    function bind(root) {
      $$('[data-settab]', root).forEach(function (b) { b.addEventListener('click', function () { st.tab = b.dataset.settab; setErr(''); refreshModal(); }); });
      var ocfs = $('#openCatsFromSets', root); if (ocfs) ocfs.addEventListener('click', function () { openCatsSheet(); });
      // 세트 목록
      $$('[data-setview]', root).forEach(function (b) { b.addEventListener('click', function () { var id = b.dataset.setview; popModal(); switchMode(id); }); });
      $$('[data-setedit]', root).forEach(function (b) { b.addEventListener('click', function () { st.editId = b.dataset.setedit; st.confirmDelId = ''; setErr(''); refreshModal(); }); });
      $$('[data-seteditcancel]', root).forEach(function (b) { b.addEventListener('click', function () { st.editId = ''; setErr(''); refreshModal(); }); });
      $$('[data-seteditok]', root).forEach(function (b) { b.addEventListener('click', function () { doRenameSet(b.dataset.seteditok, $('#setEditName', root).value, $('#setEditEmoji', root).value); }); });
      $$('[data-setdup]', root).forEach(function (b) { b.addEventListener('click', function () { doDuplicateSet(b.dataset.setdup, root); }); });
      $$('[data-setdel]', root).forEach(function (b) {
        b.addEventListener('click', function () {
          if (SETS.length <= 1) { setErr('세트가 하나뿐이라 더 지울 수 없어요. 마지막 세트는 남겨 둬요'); refreshModal(); return; }
          st.confirmDelId = b.dataset.setdel; st.editId = ''; setErr(''); refreshModal();
        });
      });
      $$('[data-setdelok]', root).forEach(function (b) { b.addEventListener('click', function () { doDeleteSet(b.dataset.setdelok); }); });
      $$('[data-setdelcancel]', root).forEach(function (b) { b.addEventListener('click', function () { st.confirmDelId = ''; setErr(''); refreshModal(); }); });
      var nsn = $('#newSetName', root); if (nsn) nsn.addEventListener('input', function () { st.newName = nsn.value; });
      var nse = $('#newSetEmoji', root); if (nse) nse.addEventListener('input', function () { st.newEmoji = nse.value; });
      var nsf = $('#newSetFrom', root); if (nsf) nsf.addEventListener('change', function () { st.newFrom = nsf.value; });
      var nsc = $('#newSetCreate', root); if (nsc) nsc.addEventListener('click', function () { doCreateFromForm(root); });
      // 요일별
      $$('[data-wd]', root).forEach(function (sel) { sel.addEventListener('change', function () { onWeekdayChange(+sel.dataset.wd, sel.value); }); });
      $$('[data-wdbulk]', root).forEach(function (sel) { sel.addEventListener('change', function () { onBulk(sel.dataset.wdbulk, sel.value); }); });
      // 날짜별
      $$('[data-caldate]', root).forEach(function (b) { b.addEventListener('click', function () { st.selDate = b.dataset.caldate; setErr(''); refreshModal(); }); });
      var cp = $('#calPrev', root); if (cp) cp.addEventListener('click', function () { st.calM--; if (st.calM < 0) { st.calM = 11; st.calY--; } refreshModal(); });
      var cn = $('#calNext', root); if (cn) cn.addEventListener('click', function () { st.calM++; if (st.calM > 11) { st.calM = 0; st.calY++; } refreshModal(); });
      var dpi = $('#datePickInput', root);
      if (dpi) dpi.addEventListener('change', function () {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(dpi.value)) return;
        st.selDate = dpi.value; st.calY = +dpi.value.slice(0, 4); st.calM = +dpi.value.slice(5, 7) - 1; setErr(''); refreshModal();
      });
      var dss = $('#dateSetSel', root); if (dss) dss.addEventListener('change', function () { onDateRuleChange(dss.value); });
      var dmc = $('#dateMakeCopy', root); if (dmc) dmc.addEventListener('click', onDateMakeCopy);
      var dcl = $('#dateClear', root); if (dcl) dcl.addEventListener('click', function () { if (!dcl.disabled) onDateRuleChange(''); });
      $$('[data-datedel]', root).forEach(function (b) {
        b.addEventListener('click', function () {
          var dr = getDateRules(); var k = b.dataset.datedel; delete dr[k];
          if (!store.set(K.dateRules, dr)) { notifySaveFail('날짜 예약을 저장하지'); refreshModal(); return; }
          applyRuleMode(new Date(), true);
          setErr(''); refreshModal();
          toast(k.slice(5).replace('-', '/') + ' 예약을 해제했어요', null, null, 2000);
          famSnapSoon();
        });
      });
    }
    pushModal({ id: 'sets', cls: 'sets-sheet', html: render, bind: bind });
  }

  /* ══════════════════════════════════════════════════════════════════════════════
     v9: 📊 공부 시간 통계 · 🏷️ 커스텀 과목 · 🎯 목표 자동 채우기 · 📅 디데이 · ✅ 오늘 할 일
     ══════════════════════════════════════════════════════════════════════════════ */
  function dateAdd(d, n) { var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
  function parseDateStr(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
    if (!m) return null;
    var d = new Date(+m[1], +m[2] - 1, +m[3]);
    return isNaN(d.getTime()) ? null : d;
  }
  function dayDiff(a, b) {
    return Math.round((new Date(b.getFullYear(), b.getMonth(), b.getDate()).getTime() - new Date(a.getFullYear(), a.getMonth(), a.getDate()).getTime()) / 86400000);
  }
  function fmtMD(ds) { var d = parseDateStr(ds); return d ? ((d.getMonth() + 1) + '/' + d.getDate()) : ''; }
  function isMathBlock(b) { var t = tagOf(b && b.tag); return t.id === 'math' || (b && b.tag === '수학'); }

  /* ───────────── 📊 공부 시간 통계 ───────────── */
  function statsSnapGet(dateStr) { var s = store.get(K.stats(dateStr), null); return (s && typeof s === 'object') ? s : null; }
  function statsDailyPlanOf(sched) {
    var min = 0, n = 0;
    (sched || []).forEach(function (b) { if (isStudy(b)) { min += b.dur; n++; } });
    return { planMin: min, planBlocks: n };
  }
  // 완료 체크할 때마다 그 순간의 블록(길이·과목·포함 여부)을 스냅샷으로 남긴다 — 나중에 일정을 고쳐도 통계가 틀어지지 않게
  function statsRecordComplete(b, mode, dateStr) {
    if (!b) return;
    dateStr = dateStr || dateKey();
    var snap = statsSnapGet(dateStr) || { v: 1, items: {} };
    if (!snap.items || typeof snap.items !== 'object') snap.items = {};
    if (!snap.planAt) {
      var pl = statsDailyPlanOf(getSched(mode || S.mode));
      snap.mode = mode || S.mode; snap.planMin = pl.planMin; snap.planBlocks = pl.planBlocks; snap.planAt = Date.now();
    }
    var tg = tagOf(b.tag);
    snap.items[b.id] = { dur: b.dur, tag: b.tag, title: b.title, mode: mode || S.mode, at: Date.now(), study: !!tg.study, color: tg.color, emoji: tg.emoji };
    store.set(K.stats(dateStr), snap);
  }
  function statsRecordUncheck(id, mode, dateStr) {
    dateStr = dateStr || dateKey();
    var snap = statsSnapGet(dateStr); if (!snap || !snap.items) return;
    if (snap.items[id]) { delete snap.items[id]; store.set(K.stats(dateStr), snap); }
  }
  function statsClearMode(mode, dateStr) {
    dateStr = dateStr || dateKey();
    var snap = statsSnapGet(dateStr); if (!snap || !snap.items) return;
    Object.keys(snap.items).forEach(function (k) { if (snap.items[k] && snap.items[k].mode === mode) delete snap.items[k]; });
    store.set(K.stats(dateStr), snap);
  }
  function logKeysForDate(dateStr) {
    var out = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i); if (!k) continue;
        if (k.indexOf('hb:log:v1:') !== 0) continue;
        var rest = k.slice('hb:log:v1:'.length);
        var idx = rest.lastIndexOf(':');
        if (idx < 0) continue;
        if (rest.slice(idx + 1) === dateStr) out.push({ key: k, mode: rest.slice(0, idx) });
      }
    } catch (e) {}
    return out;
  }
  function statsStudyForDate(dateStr) {
    var snap = statsSnapGet(dateStr);
    var items = [], seen = {}, totalMin = 0, blocks = 0;
    logKeysForDate(dateStr).forEach(function (lk) {
      var log = store.get(lk.key, {});
      if (!log || typeof log !== 'object') return;
      var schedArr = null;
      Object.keys(log).forEach(function (bid) {
        if (!log[bid]) return;
        var it = (snap && snap.items && snap.items[bid]) ? snap.items[bid] : null;
        if (!it) {
          if (schedArr === null) {
            var raw = store.get(K.sched(lk.mode), null);
            schedArr = Array.isArray(raw) ? raw : (MODE_DEFAULT[lk.mode] ? defaultSched(lk.mode) : []);
          }
          var b = null; for (var i = 0; i < schedArr.length; i++) if (schedArr[i].id === bid) { b = schedArr[i]; break; }
          if (!b) return;
          var tg = tagOf(b.tag);
          it = { dur: b.dur, tag: b.tag, title: b.title, mode: lk.mode, at: (log[bid] && log[bid].at) || 0, study: !!tg.study, color: tg.color, emoji: tg.emoji };
        }
        var dk = bid + '|' + it.tag + '|' + it.title;
        if (seen[dk]) return;
        seen[dk] = 1;
        var cur = TAG_MAP[it.tag] || null;  // 지금 과목 설정(색·포함 여부)을 우선 반영
        var rec = { tag: it.tag, dur: Math.max(0, +it.dur || 0), study: cur ? !!cur.study : it.study !== false,
          color: cur ? cur.color : (it.color || '#6C7B8A'), emoji: cur ? cur.emoji : (it.emoji || '🏷️'),
          title: it.title || '', at: it.at || 0, mode: it.mode || lk.mode };
        items.push(rec);
        if (rec.study) { totalMin += rec.dur; blocks++; }
      });
    });
    var planMin = null, planBlocks = null;
    if (snap && typeof snap.planBlocks === 'number') { planBlocks = snap.planBlocks; planMin = snap.planMin || 0; }
    return { date: dateStr, items: items, totalMin: totalMin, blocks: blocks, planBlocks: planBlocks, planMin: planMin, activity: items.length > 0 };
  }
  function statsPlanOfDay(d, ds, info, todayStr) {
    if (isPausedDate(ds)) return { planBlocks: 0, planMin: 0 };  // v13.4: 쉬는 날은 달성률 누락 감점에서 제외
    if (info.planBlocks != null) return { planBlocks: info.planBlocks, planMin: info.planMin || 0 };
    if (ds !== todayStr && !info.activity) return { planBlocks: 0, planMin: 0 };
    var mode = ds === todayStr ? S.mode : (ruleForDate(d).setId || (info.items[0] && info.items[0].mode) || null);
    if (!mode) return { planBlocks: 0, planMin: 0 };
    var sch;
    if (mode === S.mode) sch = getSched(mode);
    else { var raw = store.get(K.sched(mode), null); sch = Array.isArray(raw) ? raw : (MODE_DEFAULT[mode] ? defaultSched(mode) : []); }
    return statsDailyPlanOf(sch);
  }
  function statsRange(period) {
    var today = new Date(), todayStr = dateKey(today);
    var n = period === 'week' ? 7 : period === 'month' ? 30 : period === 'year' ? 365 : 1;
    var totalMin = 0, blocks = 0, plannedMin = 0, plannedBlocks = 0, activityDays = 0;
    var subjects = {}, dayMap = {}, daily = [];
    for (var i = n - 1; i >= 0; i--) {
      var d = dateAdd(today, -i), ds = dateKey(d);
      var info = statsStudyForDate(ds);
      dayMap[ds] = info;
      if (info.activity) activityDays++;
      totalMin += info.totalMin; blocks += info.blocks;
      info.items.forEach(function (it) {
        if (!it.study) return;
        var s = subjects[it.tag] || (subjects[it.tag] = { tag: it.tag, min: 0, color: it.color, emoji: it.emoji });
        s.min += it.dur;
      });
      var pl = statsPlanOfDay(d, ds, info, todayStr);
      plannedBlocks += pl.planBlocks; plannedMin += pl.planMin;
      daily.push({ date: ds, dow: d.getDay(), min: info.totalMin, blocks: info.blocks, planBlocks: pl.planBlocks, planMin: pl.planMin, activity: info.activity });
    }
    var rate = plannedBlocks > 0 ? Math.round(blocks / plannedBlocks * 100) : null;
    var subjList = Object.keys(subjects).map(function (k) { return subjects[k]; }).sort(function (a, b) { return b.min - a.min; });
    return { period: period, totalMin: totalMin, blocks: blocks, plannedBlocks: plannedBlocks, plannedMin: plannedMin, rate: rate, activityDays: activityDays, subjects: subjList, daily: daily, dayMap: dayMap };
  }
  function statsStreak() {
    var d = new Date();
    var guard0 = 0;
    while (guard0++ < 400 && !statsStudyForDate(dateKey(d)).activity && isPausedDate(dateKey(d))) d = dateAdd(d, -1);  // v13.4: 쉬는 날은 연속 기록을 끊지 않는다
    if (!statsStudyForDate(dateKey(d)).activity) d = dateAdd(d, -1);
    var n = 0, guard = 0;
    while (n < 400 && guard++ < 800) {
      var ds = dateKey(d);
      if (isPausedDate(ds)) { d = dateAdd(d, -1); continue; }  // 쉬는 날은 건너뛰고 이어서 센다
      if (statsStudyForDate(ds).activity) { n++; d = dateAdd(d, -1); }
      else break;
    }
    return n;
  }
  function statsFeedback(r) {
    var today = new Date(), todayStr = dateKey(today);
    var streak = statsStreak();
    var out = { streak: streak, title: '', sub: '', badges: [] };
    if (r.totalMin === 0 && r.blocks === 0) {
      out.title = '오늘 첫 블록 완료하면 바로 채워져요!';
      out.sub = streak > 0 ? ('🔥 ' + streak + '일 연속 공부 중이에요 — 오늘도 한 블록으로 이어가 볼까요?') : '블록의 동그라미를 누르면 공부 시간이 여기에 차곡차곡 쌓여요.';
      return out;
    }
    var week = statsRange('week');
    var todayInfo = r.dayMap[todayStr] || { totalMin: 0, blocks: 0 };
    if (r.period === 'today') { out.title = '오늘도 멋지게 해냈어요!'; out.sub = '오늘 ' + fmtDur(r.totalMin) + ' 공부했어요 · 완료 ' + r.blocks + '블록'; }
    else if (r.period === 'week') { out.title = '이번 주도 멋지게 달렸어요!'; out.sub = '7일 동안 ' + fmtDur(r.totalMin) + ' · 공부한 날 ' + r.activityDays + '일'; }
    else if (r.period === 'month') { out.title = '한 달 동안 꾸준했어요!'; out.sub = '30일 동안 ' + fmtDur(r.totalMin) + ' · 공부한 날 ' + r.activityDays + '일'; }
    else { out.title = '1년 동안 이만큼 쌓았어요!'; out.sub = '365일 동안 ' + fmtDur(r.totalMin) + ' · 공부한 날 ' + r.activityDays + '일'; }
    // 오늘이 이번 주 최고 기록인지
    var maxOther = 0;
    week.daily.forEach(function (d) { if (d.date !== todayStr && d.min > maxOther) maxOther = d.min; });
    if (todayInfo.totalMin > 0 && todayInfo.totalMin >= maxOther) out.badges.push('🏆 오늘 이번 주 최고 기록 달성!');
    if (r.period === 'today') {
      var yMin = statsStudyForDate(dateKey(dateAdd(today, -1))).totalMin;
      if (yMin > 0 && todayInfo.totalMin > yMin) out.badges.push('어제보다 +' + fmtDur(todayInfo.totalMin - yMin) + ' 더 공부했어요!');
      else if (yMin > 0 && todayInfo.totalMin < yMin) out.badges.push('어제보다 ' + fmtDur(yMin - todayInfo.totalMin) + ' 적었지만 오늘도 해냈어요!');
    } else {
      var span = r.period === 'week' ? 7 : r.period === 'month' ? 30 : 0;
      if (span) {
        var prevMin = 0;
        for (var k = span; k < span * 2; k++) prevMin += statsStudyForDate(dateKey(dateAdd(today, -k))).totalMin;
        if (prevMin > 0) {
          var diff = r.totalMin - prevMin;
          var nm = r.period === 'week' ? '지난주' : '지난달';
          if (diff > 0) out.badges.push(nm + '보다 +' + fmtDur(diff) + ' 더 달렸어요!');
          else if (diff < 0) out.badges.push(nm + '보다 ' + fmtDur(-diff) + ' 적었지만 괜찮아요!');
        } else out.badges.push('이번 ' + (r.period === 'week' ? '주' : '달') + ' 처음 기록을 남겼어요!');
      }
    }
    return out;
  }
  function fmtShortMin(m) {
    m = Math.round(m);
    if (m >= 60) { var h = Math.floor(m / 60), mm = m % 60; return h + 'h' + (mm ? ' ' + mm + 'm' : ''); }
    return m + 'm';
  }
  function statsSubjectHTML(r) {
    if (!r.subjects.length) return '<p class="stats-empty" id="statsSubjectsEmpty">공부 시간이 쌓이면 과목별 막대가 나타나요.</p>';
    return r.subjects.map(function (s) {
      var pct = r.totalMin ? Math.round(s.min / r.totalMin * 100) : 0;
      return '<div class="stats-subj-row" data-subj="' + esc(s.tag) + '">' +
        '<div class="stats-subj-top"><span class="stats-subj-name"><i class="stats-subj-emoji" style="--sc:' + esc(s.color) + '">' + esc(s.emoji) + '</i>' + esc(s.tag) + '</span>' +
        '<span class="stats-subj-val"><b>' + fmtDur(s.min) + '</b><em>' + pct + '%</em></span></div>' +
        '<div class="stats-subj-track"><i style="width:' + Math.max(2, pct) + '%;background:' + esc(s.color) + '"></i></div></div>';
    }).join('');
  }
  function statsChartHTML(r) {
    if (r.period === 'today') {
      var info = r.dayMap[r.daily[0].date];
      if (!info || !info.items.length) return '<p class="stats-empty" id="statsTodayEmpty">오늘 완료한 블록이 아직 없어요. 블록의 동그라미를 누르면 여기에 쌓여요.</p>';
      var list = info.items.slice().sort(function (a, b) { return (a.at || 0) - (b.at || 0); });
      return '<ul class="stats-today" id="statsTodayList">' + list.map(function (it) {
        return '<li class="stats-today-item' + (it.study ? '' : ' no-study') + '"><i class="stj-dot" style="background:' + esc(it.color) + '"></i>' +
          '<span class="stj-title">' + esc(it.emoji + ' ' + it.tag + ' · ' + it.title) + '</span><b class="stj-dur">' + fmtDur(it.dur) + '</b></li>';
      }).join('') + '</ul>';
    }
    if (r.period === 'week') {
      var max = 1; r.daily.forEach(function (d) { if (d.min > max) max = d.min; });
      var todayK = dateKey();
      return '<div class="sc-week" id="statsChart">' + r.daily.map(function (d) {
        var h = d.min > 0 ? Math.max(8, Math.round(d.min / max * 86)) : 4;
        var dt = parseDateStr(d.date);
        return '<div class="sc-col' + (d.date === todayK ? ' today' : '') + '" data-date="' + d.date + '" title="' + esc(fmtMD(d.date) + ' · ' + fmtDur(d.min)) + '">' +
          '<span class="sc-val">' + (d.min ? fmtShortMin(d.min) : '') + '</span>' +
          '<i class="sc-bar" style="height:' + h + 'px"></i>' +
          '<span class="sc-lab">' + WK_SHORT[dt.getDay()] + '</span></div>';
      }).join('') + '</div>';
    }
    if (r.period === 'month') {
      var now = new Date(), y = now.getFullYear(), m = now.getMonth();
      var startDow = new Date(y, m, 1).getDay(), daysInMonth = new Date(y, m + 1, 0).getDate();
      var from = dateKey(dateAdd(now, -29)), todayStr = dateKey(now);
      var maxDay = 1; r.daily.forEach(function (d) { if (d.min > maxDay) maxDay = d.min; });
      var cells = '';
      for (var i = 0; i < startDow; i++) cells += '<span class="grass-cell empty"></span>';
      for (var dd = 1; dd <= daysInMonth; dd++) {
        var ds = y + '-' + pad(m + 1) + '-' + pad(dd);
        var info2 = r.dayMap[ds];
        var inRange = ds >= from && ds <= todayStr;
        var min = info2 ? info2.totalMin : 0;
        var lv = (inRange && min > 0) ? Math.min(4, Math.max(1, Math.ceil(min / maxDay * 4))) : 0;
        cells += '<span class="grass-cell' + (lv ? ' g' + lv : '') + (ds === todayStr ? ' today' : '') + (!inRange ? ' out' : '') + '" data-date="' + ds + '" title="' + esc((m + 1) + '월 ' + dd + '일 · ' + (min ? fmtDur(min) : '기록 없음')) + '"><span>' + dd + '</span></span>';
      }
      var studied = r.daily.filter(function (d) { return d.min > 0; }).length;
      return '<div class="grass-wrap" id="statsChart"><div class="cal-grid grass-grid">' +
        ['일', '월', '화', '수', '목', '금', '토'].map(function (w) { return '<span class="cal-dow">' + w + '</span>'; }).join('') + cells + '</div>' +
        '<div class="grass-legend"><span>공부한 날 <b>' + studied + '일</b> / 최근 30일</span><span class="grass-key">적음 <i class="grass-cell g1"></i><i class="grass-cell g2"></i><i class="grass-cell g3"></i><i class="grass-cell g4"></i> 많음</span></div></div>';
    }
    // year — 12개월 막대
    var yr = new Date().getFullYear();
    var months = []; for (var mm = 0; mm < 12; mm++) months.push(0);
    r.daily.forEach(function (d) { var dt = parseDateStr(d.date); if (dt && dt.getFullYear() === yr) months[dt.getMonth()] += d.min; });
    var mx = 1; months.forEach(function (v) { if (v > mx) mx = v; });
    var curM = new Date().getMonth();
    return '<div class="sc-week sc-year" id="statsChart">' + months.map(function (v, i) {
      var h = v > 0 ? Math.max(8, Math.round(v / mx * 86)) : 4;
      return '<div class="sc-col' + (curM === i ? ' today' : '') + '" data-month="' + (i + 1) + '" title="' + esc((i + 1) + '월 · ' + fmtDur(v)) + '">' +
        '<span class="sc-val">' + (v ? fmtShortMin(v) : '') + '</span><i class="sc-bar" style="height:' + h + 'px"></i><span class="sc-lab">' + (i + 1) + '</span></div>';
    }).join('') + '</div>';
  }
  function statsFeedbackHTML(r, fb) {
    var badges = fb.badges.map(function (b) { return '<span class="fb-badge">' + esc(b) + '</span>'; }).join('');
    if (fb.streak > 0) badges = '<span class="fb-badge streak">🔥 ' + fb.streak + '일 연속!</span>' + badges;
    return '<b class="fb-title">' + esc(fb.title) + '</b><span class="fb-sub">' + esc(fb.sub) + '</span>' + (badges ? '<div class="fb-badges">' + badges + '</div>' : '');
  }
  var statsState = { period: 'today' };
  function statsPeriodLabel(p) { return p === 'week' ? '최근 7일' : p === 'month' ? '최근 30일' : p === 'year' ? '최근 1년' : '오늘'; }
  function renderStatsSheet() {
    var period = statsState.period;
    var r = statsRange(period);
    var fb = statsFeedback(r);
    var labels = { today: '오늘', week: '1주일', month: '한 달', year: '1년' };
    var tabs = ['today', 'week', 'month', 'year'].map(function (p) {
      return '<button type="button" role="tab" data-period="' + p + '" class="' + (p === period ? 'active' : '') + '" aria-selected="' + (p === period) + '">' + labels[p] + '</button>';
    }).join('');
    var now = new Date();
    var rangeTxt = period === 'today' ? dateKo(now, true) : (statsPeriodLabel(period) + ' (' + fmtMD(r.daily[0].date) + '–' + fmtMD(r.daily[r.daily.length - 1].date) + ')');
    var chartTitle, chartRange;
    if (period === 'today') { chartTitle = '✅ 오늘 완료한 블록'; chartRange = '공부 시간에 포함된 것만 합산'; }
    else if (period === 'week') { chartTitle = '📅 최근 7일 막대'; chartRange = '요일마다 공부한 시간'; }
    else if (period === 'month') { chartTitle = '🗓 이번 달 달력 잔디'; chartRange = '진할수록 오래 공부한 날'; }
    else { chartTitle = '📆 올해 월별 공부 시간'; chartRange = now.getFullYear() + '년 1~12월'; }
    return '<div class="sheet-grip"></div>' +
      '<h2 class="sheet-title">📊 공부 시간 통계</h2>' +
      '<p class="sheet-sub">완료한 블록을 기준으로 모았어요 · ‘🏷️ 과목·종류’에서 ‘공부 시간 통계에 포함’을 켠 과목만 공부 시간에 들어가요.</p>' +
      '<div class="stats-tabs" id="statsTabs" role="tablist" aria-label="기간">' + tabs + '</div>' +
      '<section class="stats-hero" id="statsHero">' +
        '<div class="stats-hero-label" id="statsRangeLabel">' + esc(rangeTxt) + ' 공부한 시간</div>' +
        '<div class="stats-total" id="statsTotal">' + (r.totalMin ? fmtDur(r.totalMin) : '0분') + '</div>' +
        '<div class="stats-meta">' +
          '<span class="stats-chip" id="statsChipBlocks">✅ 완료 <b id="statsBlocks">' + r.blocks + '</b>블록</span>' +
          '<span class="stats-chip" id="statsChipRate">🎯 달성률 <b id="statsRate">' + (r.rate == null ? '—' : r.rate + '%') + '</b></span>' +
          '<span class="stats-chip" id="statsChipStreak">🔥 <b id="statsStreak">' + fb.streak + '</b>일 연속</span>' +
        '</div>' +
      '</section>' +
      '<section class="stats-feedback" id="statsFeedback" data-period="' + period + '">' + statsFeedbackHTML(r, fb) + '</section>' +
      '<section class="stats-sec">' +
        '<div class="stats-sec-title"><span>📚 과목별 공부 시간</span><em id="statsSubjTotal">' + (r.totalMin ? fmtDur(r.totalMin) : '') + '</em></div>' +
        '<div class="stats-subjects" id="statsSubjects">' + statsSubjectHTML(r) + '</div>' +
      '</section>' +
      '<section class="stats-sec">' +
        '<div class="stats-sec-title"><span id="statsChartTitle">' + chartTitle + '</span><em>' + chartRange + '</em></div>' +
        '<div class="stats-chart" id="statsChartWrap">' + statsChartHTML(r) + '</div>' +
      '</section>' +
      '<section class="stats-sec" id="statsReviewSec">' +
        '<div class="stats-sec-title"><span>🌙 밤 정리 회고</span><em>최근 7일</em></div>' +
        reviewsHTML() +
      '</section>' +
      '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:12px">닫기</button>';
  }
  function reviewsHTML() {
    var out = [];
    for (var i = 0; i < 7; i++) {
      var ds = dateKey(dateAdd(new Date(), -i));
      var r = getReview(ds);
      if (r && (r.memo || r.moved)) {
        out.push('<div class="review-item" data-review="' + ds + '"><b>🌙 ' + fmtMD(ds) + (r.moved ? (' · ' + r.moved + '개 내일로') : '') + '</b>' + (r.memo ? '<span>' + esc(r.memo) + '</span>' : '') + '</div>');
      }
    }
    return out.length ? ('<div class="review-list" id="reviewList">' + out.join('') + '</div>') : '<p class="stats-empty" id="reviewEmpty">아직 밤 정리 회고가 없어요. 오늘 탭 체크리스트 아래 ‘🌙 밤 1분 정리’로 하루를 한 줄 남겨 보세요.</p>';
  }
  function bindStatsSheet(root) {
    $$('#statsTabs [data-period]', root).forEach(function (b) {
      b.addEventListener('click', function () { statsState.period = b.dataset.period; refreshModal(); });
    });
  }
  function openStatsSheet(initial) {
    if (initial) statsState.period = initial;
    pushModal({ id: 'stats', cls: 'stats-sheet', html: renderStatsSheet, bind: bindStatsSheet });
  }

  /* ───────────── 🏷️ 과목·종류 관리 ───────────── */
  function openCatsSheet() {
    var st = { editId: '', confirmDelId: '', err: '', form: null };
    function newForm() { return { emoji: '🏷️', name: '', color: CAT_PALETTE[0].color, study: true }; }
    st.form = newForm();
    function render() {
      var list = TAGS.map(function (t) {
        var h = '<div class="cat-card" data-catcard="' + esc(t.id) + '">' +
          '<div class="cat-row">' +
            '<span class="cat-swatch" style="--sc:' + esc(t.color) + '"><i>' + esc(t.emoji) + '</i></span>' +
            '<div class="cat-name"><b>' + esc(t.name) + '</b><small>' + (t.builtin ? '기본 과목' : '내가 만든 과목') + ' · ' + (t.study ? '공부 시간 통계 포함' : '통계에서 제외') + '</small></div>' +
            '<div class="cat-btns">' +
              '<button type="button" class="btn btn-ghost btn-sm" data-catedit="' + esc(t.id) + '" aria-label="' + esc(t.name) + ' 수정">✏️</button>' +
              '<button type="button" class="btn btn-danger-soft btn-sm" data-catdel="' + esc(t.id) + '" aria-label="' + esc(t.name) + ' 삭제">🗑</button>' +
            '</div>' +
          '</div>';
        if (st.confirmDelId === t.id) {
          var used = catInUseCount(t.name);
          var fbName = catFallbackName(t);
          h += '<div class="cat-confirm"><p>' + (used ? ('이 과목을 쓰는 블록 <b>' + used + '개</b>가 있어요. 삭제하면 ‘' + esc(fbName) + '’로 안전하게 바뀌어요.') : ('‘' + esc(t.name) + '’ 과목을 삭제할까요?')) + '</p>' +
            '<div class="set-btns"><button type="button" class="btn btn-danger-soft btn-sm" data-catdelok="' + esc(t.id) + '">🗑 삭제</button>' +
            '<button type="button" class="btn btn-ghost btn-sm" data-catdelcancel="1">취소</button></div></div>';
        }
        h += '</div>';
        return h;
      }).join('');
      var f = st.form;
      var editing = !!st.editId;
      var swatches = CAT_PALETTE.map(function (p) {
        return '<button type="button" class="cat-color' + (f.color.toLowerCase() === p.color.toLowerCase() ? ' active' : '') + '" data-catcolor="' + p.color + '" style="--sc:' + p.color + '" aria-label="' + p.label + ' 색" title="' + p.label + '"></button>';
      }).join('');
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">🏷️ 과목·종류 관리</h2>' +
        '<p class="sheet-sub">블록에 붙이는 과목을 내 마음대로 추가·수정해요. 바꾸면 일정 카드·시간표 막대·목표 자동 채우기·통계 그래프에 바로 반영돼요.</p>' +
        '<div class="cat-list" id="catList">' + list + '</div>' +
        '<div class="cat-form" id="catForm">' +
          '<b>' + (editing ? '✏️ 과목 수정' : '＋ 새 과목 추가') + '</b>' +
          '<div class="cat-form-row">' +
            '<input class="f-input f-sm cat-emoji-in" id="catEmoji" type="text" maxlength="4" value="' + esc(f.emoji) + '" aria-label="과목 이모지">' +
            '<input class="f-input f-sm" id="catName" type="text" maxlength="12" placeholder="예) 코딩 · 태권도 · 논술" value="' + esc(f.name) + '" aria-label="과목 이름">' +
          '</div>' +
          '<div class="cat-colors" id="catColors" role="radiogroup" aria-label="과목 색">' + swatches + '</div>' +
          '<label class="ripple-row cat-study-row"><input type="checkbox" id="catStudy" ' + (f.study ? 'checked' : '') + '><span class="ripple-txt"><b>공부 시간 통계에 포함</b><small>체크를 끄면 운동·놀이처럼 공부 시간에서 빠져요</small></span></label>' +
          '<div class="edit-err" id="catErr" role="alert">' + esc(st.err) + '</div>' +
          '<div class="sheet-actions">' +
            (editing ? '<button type="button" class="btn btn-ghost" id="catCancel">취소</button>' : '') +
            '<button type="button" class="btn btn-primary" id="catSave">' + (editing ? '저장' : '＋ 추가') + '</button>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:10px">닫기</button>';
    }
    function afterCatsChanged() {
      if (S.tab === 'schedule') renderSchedule();
      else if (S.tab === 'edit') renderEdit();
    }
    pushModal({
      id: 'cats', cls: 'cats-sheet', html: render,
      bind: function (root) {
        $$('[data-catedit]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var id = b.dataset.catedit, c = null;
            for (var i = 0; i < TAGS.length; i++) if (TAGS[i].id === id) c = TAGS[i];
            if (!c) return;
            st.editId = id; st.confirmDelId = ''; st.err = '';
            st.form = { emoji: c.emoji, name: c.name, color: c.color, study: !!c.study };
            refreshModal();
          });
        });
        $$('[data-catdel]', root).forEach(function (b) {
          b.addEventListener('click', function () { st.confirmDelId = b.dataset.catdel; st.editId = ''; st.form = newForm(); st.err = ''; refreshModal(); });
        });
        $$('[data-catdelok]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var id = b.dataset.catdelok, name = '';
            for (var i = 0; i < TAGS.length; i++) if (TAGS[i].id === id) name = TAGS[i].name;
            var res = deleteCat(id);
            if (!res.ok) { st.err = res.err; refreshModal(); return; }
            st.confirmDelId = ''; st.err = '';
            afterCatsChanged(); refreshModal();
            toast('🗑 ‘' + name + '’ 과목을 삭제했어요' + (res.moved ? (' · 블록 ' + res.moved + '개를 ‘' + res.fallback + '’로 옮겼어요') : ''), null, null, 2600);
          });
        });
        $$('[data-catdelcancel]', root).forEach(function (b) {
          b.addEventListener('click', function () { st.confirmDelId = ''; refreshModal(); });
        });
        var em = $('#catEmoji', root); if (em) em.addEventListener('input', function () { st.form.emoji = em.value; });
        var nm = $('#catName', root); if (nm) nm.addEventListener('input', function () { st.form.name = nm.value; });
        var sv = $('#catStudy', root); if (sv) sv.addEventListener('change', function () { st.form.study = sv.checked; });
        $$('#catColors [data-catcolor]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var nmv = $('#catName', root), emv = $('#catEmoji', root), svv = $('#catStudy', root);
            if (nmv) st.form.name = nmv.value;
            if (emv) st.form.emoji = emv.value;
            if (svv) st.form.study = svv.checked;
            st.form.color = b.dataset.catcolor;
            refreshModal();
          });
        });
        var cc = $('#catCancel', root);
        if (cc) cc.addEventListener('click', function () { st.editId = ''; st.form = newForm(); st.err = ''; refreshModal(); });
        var cs = $('#catSave', root);
        if (cs) cs.addEventListener('click', function () {
          var name = ($('#catName', root).value || '').trim();
          var emoji = ($('#catEmoji', root).value || '').trim() || '🏷️';
          var study = !!($('#catStudy', root) && $('#catStudy', root).checked);
          var res = st.editId ? updateCat(st.editId, name, emoji, st.form.color, study) : addCat(name, emoji, st.form.color, study);
          if (!res.ok) { st.err = res.err; refreshModal(); return; }
          var wasEdit = !!st.editId;
          st.editId = ''; st.form = newForm(); st.err = '';
          afterCatsChanged(); refreshModal();
          toast((wasEdit ? '🏷️ 과목을 수정했어요' : '🏷️ 과목을 추가했어요') + ' · ' + emoji + ' ' + name + (res.moved ? (' · 블록 ' + res.moved + '개도 함께 바뀌었어요') : ''), null, null, 2600);
        });
      }
    });
  }

  /* ───────────── 📅 디데이 ───────────── */
  function getDdays() {
    var saved = store.get(K.ddays, null);
    var arr = (saved && Array.isArray(saved.ddays)) ? saved.ddays : [];
    var out = [];
    arr.forEach(function (d) {
      if (!d || typeof d !== 'object' || !parseDateStr(d.date)) return;
      var title = String(d.title || '').trim().slice(0, 30);
      if (!title) return;
      out.push({ id: String(d.id || uid('dd')), title: title, date: d.date, emoji: String(d.emoji || '🎯').trim().slice(0, 4) || '🎯', pinned: !!d.pinned });
    });
    return out;
  }
  function saveDdays(list) { return store.set(K.ddays, { version: 1, ddays: list }); }
  function ddayLabelOf(dateStr) {
    var p = parseDateStr(dateStr); if (!p) return '';
    var diff = dayDiff(new Date(), p);
    if (diff === 0) return 'D-Day';
    return diff > 0 ? ('D-' + diff) : ('D+' + (-diff));
  }
  function ddayAbs(ds) { var p = parseDateStr(ds); return p ? Math.abs(dayDiff(new Date(), p)) : 99999; }
  function ddaySort(list) {
    return list.slice().sort(function (a, b) {
      if (!!b.pinned !== !!a.pinned) return b.pinned ? 1 : -1;
      return ddayAbs(a.date) - ddayAbs(b.date) || (a.date < b.date ? -1 : 1);
    });
  }
  function openDdaySheet(editId) {
    var st = { editId: editId || '', confirmDelId: '', err: '', form: { emoji: '🎯', title: '', date: dateKey(dateAdd(new Date(), 7)) } };
    if (st.editId) {
      var all = getDdays();
      for (var i = 0; i < all.length; i++) if (all[i].id === st.editId) st.form = { emoji: all[i].emoji, title: all[i].title, date: all[i].date };
    }
    function render() {
      var list = ddaySort(getDdays());
      var rows = list.map(function (d) {
        var lab = ddayLabelOf(d.date), dt = parseDateStr(d.date);
        var cls = 'dday-item' + (d.pinned ? ' pinned' : '') + (lab === 'D-Day' ? ' is-today' : (/^D\+/.test(lab) ? ' is-past' : ''));
        var h = '<div class="' + cls + '" data-dday="' + esc(d.id) + '">' +
          '<span class="dday-emoji">' + esc(d.emoji) + '</span>' +
          '<div class="dday-main"><b>' + esc(d.title) + '</b><small>' + dt.getFullYear() + '년 ' + (dt.getMonth() + 1) + '월 ' + dt.getDate() + '일 (' + WK_SHORT[dt.getDay()] + ')</small></div>' +
          '<b class="dday-label">' + lab + '</b>' +
          '<button type="button" class="dday-icon dday-pin' + (d.pinned ? ' on' : '') + '" data-ddaypin="' + esc(d.id) + '" aria-pressed="' + (!!d.pinned) + '" aria-label="대표로 핀 고정" title="대표로 핀 고정">📌</button>' +
          '<button type="button" class="dday-icon" data-ddayedit="' + esc(d.id) + '" aria-label="디데이 수정" title="수정">✏️</button>' +
          '<button type="button" class="dday-icon dday-del" data-ddaydel="' + esc(d.id) + '" aria-label="디데이 삭제" title="삭제">✕</button>' +
        '</div>';
        if (st.confirmDelId === d.id) {
          h += '<div class="cat-confirm"><p>‘' + esc(d.title) + '’ 디데이를 지울까요?</p><div class="set-btns">' +
            '<button type="button" class="btn btn-danger-soft btn-sm" data-ddaydelok="' + esc(d.id) + '">삭제</button>' +
            '<button type="button" class="btn btn-ghost btn-sm" data-ddaydelcancel="1">취소</button></div></div>';
        }
        return h;
      }).join('');
      var editing = !!st.editId;
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">📅 디데이 관리</h2>' +
        '<p class="sheet-sub">시험·행사·크리스마스처럼 기다리는 날을 적어 두면 오늘 화면 맨 위에 D-며칠로 보여요. 📌를 누르면 대표로 고정돼요.</p>' +
        '<div class="dday-list" id="ddayList">' + (rows || '<p class="stats-empty" id="ddayEmpty">아직 디데이가 없어요. 아래에서 첫 디데이를 추가해 보세요.</p>') + '</div>' +
        '<div class="dday-form" id="ddayForm">' +
          '<b>' + (editing ? '✏️ 디데이 수정' : '＋ 새 디데이 추가') + '</b>' +
          '<div class="dday-form-row">' +
            '<input class="f-input f-sm cat-emoji-in" id="ddayEmoji" type="text" maxlength="4" value="' + esc(st.form.emoji) + '" aria-label="디데이 이모지">' +
            '<input class="f-input f-sm" id="ddayTitle" type="text" maxlength="30" placeholder="예) 수학 단원평가 · 크리스마스" value="' + esc(st.form.title) + '" aria-label="디데이 제목">' +
          '</div>' +
          '<input class="f-input f-sm" id="ddayDate" type="date" value="' + esc(st.form.date) + '" aria-label="디데이 날짜">' +
          '<div class="edit-err" id="ddayErr" role="alert">' + esc(st.err) + '</div>' +
          '<div class="sheet-actions">' +
            (editing ? '<button type="button" class="btn btn-ghost" id="ddayCancel">취소</button>' : '') +
            '<button type="button" class="btn btn-primary" id="ddaySave">' + (editing ? '저장' : '＋ 추가') + '</button>' +
          '</div>' +
        '</div>' +
        '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:10px">닫기</button>';
    }
    function saveDday() {
      var root = $('#modalRoot');
      var title = ($('#ddayTitle', root).value || '').trim();
      var emoji = ($('#ddayEmoji', root).value || '').trim() || '🎯';
      var date = ($('#ddayDate', root).value || '').trim();
      if (!title) { st.err = '디데이 제목을 적어 주세요'; refreshModal(); return; }
      if (!parseDateStr(date)) { st.err = '날짜를 골라 주세요'; refreshModal(); return; }
      var list = getDdays();
      if (st.editId) {
        for (var i = 0; i < list.length; i++) if (list[i].id === st.editId) { list[i].title = title.slice(0, 30); list[i].emoji = emoji.slice(0, 4); list[i].date = date; }
      } else {
        list.push({ id: uid('dd'), title: title.slice(0, 30), date: date, emoji: emoji.slice(0, 4), pinned: list.length === 0 });
      }
      if (!saveDdays(list)) { st.err = '저장 공간이 부족해 디데이를 저장하지 못했어요'; refreshModal(); return; }
      var wasEdit = !!st.editId;
      st.editId = ''; st.err = '';
      st.form = { emoji: '🎯', title: '', date: dateKey(dateAdd(new Date(), 7)) };
      if (S.tab === 'schedule') renderSchedule();
      refreshModal();
      toast((wasEdit ? '📅 디데이를 수정했어요' : '📅 디데이를 추가했어요') + ' · ' + emoji + ' ' + title + ' ' + ddayLabelOf(date), null, null, 2400);
    }
    pushModal({
      id: 'ddays', cls: 'ddays-sheet', html: render,
      bind: function (root) {
        $$('[data-ddaypin]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var list = getDdays(), id = b.dataset.ddaypin, cur = false;
            list.forEach(function (d) { if (d.id === id) { d.pinned = !d.pinned; cur = d.pinned; } });
            if (!saveDdays(list)) { st.err = '저장 공간이 부족해 핀을 저장하지 못했어요'; refreshModal(); return; }
            st.err = '';
            if (S.tab === 'schedule') renderSchedule();
            refreshModal();
            toast(cur ? '📌 대표 디데이로 핀 고정했어요' : '📌 핀 고정을 풀었어요', null, null, 1800);
          });
        });
        $$('[data-ddayedit]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var all = getDdays(), id = b.dataset.ddayedit;
            for (var i = 0; i < all.length; i++) if (all[i].id === id) st.form = { emoji: all[i].emoji, title: all[i].title, date: all[i].date };
            st.editId = id; st.confirmDelId = ''; st.err = '';
            refreshModal();
          });
        });
        $$('[data-ddaydel]', root).forEach(function (b) {
          b.addEventListener('click', function () { st.confirmDelId = b.dataset.ddaydel; st.editId = ''; st.form = { emoji: '🎯', title: '', date: dateKey(dateAdd(new Date(), 7)) }; st.err = ''; refreshModal(); });
        });
        $$('[data-ddaydelok]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var id = b.dataset.ddaydelok, list = getDdays(), gone = null;
            list = list.filter(function (d) { if (d.id === id) { gone = d; return false; } return true; });
            if (!saveDdays(list)) { st.err = '저장 공간이 부족해 삭제하지 못했어요'; refreshModal(); return; }
            st.confirmDelId = ''; st.err = '';
            if (S.tab === 'schedule') renderSchedule();
            refreshModal();
            toast('🗑 디데이를 삭제했어요' + (gone ? ' · ' + gone.title : ''), null, null, 2000);
          });
        });
        $$('[data-ddaydelcancel]', root).forEach(function (b) {
          b.addEventListener('click', function () { st.confirmDelId = ''; refreshModal(); });
        });
        var dc = $('#ddayCancel', root);
        if (dc) dc.addEventListener('click', function () { st.editId = ''; st.form = { emoji: '🎯', title: '', date: dateKey(dateAdd(new Date(), 7)) }; st.err = ''; refreshModal(); });
        var ds = $('#ddaySave', root);
        if (ds) ds.addEventListener('click', saveDday);
        var dt = $('#ddayTitle', root);
        if (dt) dt.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); saveDday(); } });
      }
    });
  }

  /* ───────────── ✅ v13: 프랭클린 플래너 + 아이젠하워 체크리스트 ─────────────
     기존 hb:todos:v1:{date} 의 {id,text,done,at} 항목을 그대로 읽는다(하위 호환).
     추가 필드: status(todo|done|deferred|cancelled) · priority(A|B|C|D) · dueType(today|tomorrow|date|week|month|nextmonth|none) · dueDate · dueTime(오늘만)
     정렬: 미완료 → 오늘까지 마감(시각 빠른 순) → 우선순위 A → C(급·덜중요) → B(중요·여유) → D(여유) → 완료/이월/취소는 아래로 */
  var TODO_PRI = {
    A: { id: 'A', emoji: '🔴', chip: '지금 꼭', name: '급하고 중요', desc: '급하고 중요 — 지금 꼭!', rank: 0 },
    C: { id: 'C', emoji: '🟠', chip: '먼저 처리', name: '급하고 덜 중요', desc: '급하고 덜 중요 — 먼저 처리', rank: 1 },
    B: { id: 'B', emoji: '🔵', chip: '중요·여유', name: '중요·여유', desc: '중요한데 여유 있음', rank: 2 },
    D: { id: 'D', emoji: '⚪', chip: '여유', name: '여유', desc: '여유 있게 하면 되는 일', rank: 3 }
  };
  var TODO_PRI_ORDER = ['A', 'C', 'B', 'D'];
  var TODO_DUE_ORDER = ['today', 'tomorrow', 'date', 'week', 'month', 'nextmonth', 'none'];
  var TODO_DUE_LABEL = { today: '오늘', tomorrow: '내일', date: '날짜 지정', week: '이번 주까지', month: '이번 달까지', nextmonth: '다음 달까지', none: '기한 없음' };
  var TODO_STATUS = {
    todo: { sym: '○', label: '할 일' },
    done: { sym: '✓', label: '완료' },
    deferred: { sym: '→', label: '내일로 이월' },
    cancelled: { sym: '✕', label: '취소' }
  };
  var TODO_STATUS_CYCLE = ['todo', 'done', 'deferred', 'cancelled'];
  var todoAdd = { pri: 'A', dueType: 'today', dueDate: '', dueTime: '', text: '' };
  var focusTodoInput = false;

  function todosOpenPref() { var v = store.get(K.todosOpen, '1'); return !(v === '0' || v === 0 || v === false); }
  function saveTodosOpen(open) { store.set(K.todosOpen, open ? '1' : '0'); }

  function normTodo(t) {
    if (!t || typeof t !== 'object') return null;
    var text = String(t.text || '').trim().slice(0, 60);
    if (!text) return null;
    var status = TODO_STATUS[t.status] ? t.status : (t.done ? 'done' : 'todo');
    var priority = TODO_PRI[t.priority] ? t.priority : 'B';
    var dueType = TODO_DUE_LABEL[t.dueType] ? t.dueType : 'none';
    var dueDate = /^\d{4}-\d{2}-\d{2}$/.test(String(t.dueDate || '')) ? t.dueDate : '';
    var dueTime = /^\d{2}:\d{2}$/.test(String(t.dueTime || '')) ? t.dueTime : '';
    if (dueType === 'date' && !dueDate) dueType = 'none';
    if (dueType !== 'today') dueTime = '';
    var out = {
      id: String(t.id || uid('td')), text: text, done: status === 'done', status: status,
      priority: priority, dueType: dueType, dueDate: dueType === 'date' ? dueDate : '',
      dueTime: dueType === 'today' ? dueTime : '', at: +t.at || 0
    };
    if (t.from) out.from = String(t.from);
    if (t.carriedFrom) out.carriedFrom = String(t.carriedFrom);
    if (t.doneAt) out.doneAt = +t.doneAt;
    if (t.updatedAt) out.updatedAt = +t.updatedAt;
    return out;
  }
  function getTodos(dateStr) {
    var a = store.get(K.todos(dateStr || dateKey()), []);
    if (!Array.isArray(a)) return [];
    var out = [];
    a.forEach(function (t) { var n = normTodo(t); if (n) out.push(n); });
    return out;
  }
  function saveTodos(dateStr, list) { return store.set(K.todos(dateStr || dateKey()), list); }

  function todoIsTodayDue(it, todayK) {
    if (it.dueType === 'today') return true;
    return it.dueType === 'date' && it.dueDate === (todayK || dateKey());
  }
  function todoDueBucket(it) {
    if (it.dueType === 'tomorrow') return 0;
    if (it.dueType === 'date') return 1;
    if (it.dueType === 'week') return 2;
    if (it.dueType === 'month') return 3;
    if (it.dueType === 'nextmonth') return 4;
    return 5;
  }
  function todoSort(list) {
    var todayK = dateKey();
    return list.slice().sort(function (a, b) {
      var ca = a.status !== 'todo', cb = b.status !== 'todo';
      if (ca !== cb) return ca ? 1 : -1;
      if (ca && cb) return 0;
      var ta = todoIsTodayDue(a, todayK), tb = todoIsTodayDue(b, todayK);
      if (ta !== tb) return ta ? -1 : 1;
      if (ta) {
        var ma = a.dueTime ? parseHM(a.dueTime) : 1440, mb = b.dueTime ? parseHM(b.dueTime) : 1440;
        if (ma !== mb) return ma - mb;
        var ra = TODO_PRI[a.priority].rank, rb = TODO_PRI[b.priority].rank;
        if (ra !== rb) return ra - rb;
        return (a.at || 0) - (b.at || 0);
      }
      var pa = TODO_PRI[a.priority].rank, pb = TODO_PRI[b.priority].rank;
      if (pa !== pb) return pa - pb;
      var da = todoDueBucket(a), db = todoDueBucket(b);
      if (da !== db) return da - db;
      if (a.dueType === 'date' && b.dueType === 'date' && a.dueDate !== b.dueDate) return a.dueDate < b.dueDate ? -1 : 1;
      return (a.at || 0) - (b.at || 0);
    });
  }
  // 기한 표시 규칙: 오늘까지만 시각을 보여 주고(오늘 18:00까지 · 지난 시각은 마감 지남),
  // 오늘이 아닌 기한은 시간 없이 내일 / 12/28까지 / 이번 주까지 / 이번 달까지 / 다음 달까지
  function todoDueInfo(it, now) {
    if (!it || it.dueType === 'none') return null;
    if (it.dueType === 'today') {
      var overdue = false;
      if (it.status === 'todo' && it.dueTime) { var m = parseHM(it.dueTime); if (m != null && nowMins(now) > m) overdue = true; }
      return { text: '오늘' + (it.dueTime ? ' ' + it.dueTime + '까지' : '까지'), cls: 'today' + (overdue ? ' overdue-due' : ''), overdue: overdue };
    }
    if (it.dueType === 'tomorrow') return { text: '내일', cls: 'soft', overdue: false };
    if (it.dueType === 'date') { var p = parseDateStr(it.dueDate); return { text: p ? ((p.getMonth() + 1) + '/' + p.getDate() + '까지') : '날짜까지', cls: 'soft', overdue: false }; }
    return { text: TODO_DUE_LABEL[it.dueType] || '', cls: 'soft', overdue: false };
  }

  function todoAddFormHTML() {
    var st = todoAdd;
    var priBtns = TODO_PRI_ORDER.map(function (p) {
      var m = TODO_PRI[p];
      return '<button type="button" class="todo-pri-chip' + (st.pri === p ? ' on' : '') + '" data-todo-pri="' + p + '" aria-pressed="' + (st.pri === p) + '" aria-label="' + esc(m.emoji + ' ' + p + ' ' + m.name) + '" title="' + esc(m.emoji + ' ' + p + ' ' + m.name) + '">' + m.emoji + ' ' + m.chip + '</button>';
    }).join('');
    var dueOpts = TODO_DUE_ORDER.map(function (d) { return '<option value="' + d + '"' + (st.dueType === d ? ' selected' : '') + '>' + TODO_DUE_LABEL[d] + '</option>'; }).join('');
    var dateVal = st.dueDate || dateKey(dateAdd(new Date(), 1));
    return '<div class="todo-add-box" id="todoAddBox">' +
      '<div class="todo-input-row"><input id="todoInput" class="f-input f-sm todo-input" type="text" maxlength="60" placeholder="할 일 한 줄 (예) 수학 문제집 2장" autocomplete="off" aria-label="오늘 잊지 않을 일" value="' + esc(st.text || '') + '">' +
        '<button type="button" class="btn btn-primary todo-add" id="todoAddBtn" aria-label="할 일 추가">＋</button></div>' +
      '<div class="todo-opt-row">' +
        '<div class="todo-pri-pick" id="todoPriPick" role="group" aria-label="우선순위">' + priBtns + '</div>' +
        '<select id="todoDueSel" class="todo-due-sel" aria-label="기한 유형">' + dueOpts + '</select>' +
        '<button type="button" class="todo-time-btn" id="todoTimeBtn"' + (st.dueType === 'today' ? '' : ' hidden') + '>' + (st.dueTime ? ('🕐 ' + st.dueTime + '까지') : '🕐 시각 선택') + '</button>' +
        '<div class="todo-date-row" id="todoDateRow"' + (st.dueType === 'date' ? '' : ' hidden') + '><input type="date" id="todoAddDate" class="f-input f-sm" value="' + esc(dateVal) + '" aria-label="기한 날짜"></div>' +
      '</div>' +
    '</div>';
  }
  function todoItemHTML(it, rank, isBig3, now) {
    var pri = TODO_PRI[it.priority] || TODO_PRI.B;
    var st = TODO_STATUS[it.status] || TODO_STATUS.todo;
    var due = todoDueInfo(it, now);
    var todayDueOpen = it.status === 'todo' && todoIsTodayDue(it);
    var next = TODO_STATUS[TODO_STATUS_CYCLE[(TODO_STATUS_CYCLE.indexOf(it.status) + 1) % 4]];
    var cls = 'todo-item st-' + it.status + ' pri-' + it.priority + (todayDueOpen ? ' due-today-open' : '') + (isBig3 ? ' is-big3' : '') + (due && due.overdue ? ' is-overdue' : '');
    var meta = '';
    if (due) meta += '<span class="todo-due ' + due.cls + '">' + esc(due.text) + '</span>';
    if (due && due.overdue) meta += '<span class="todo-overdue" id="todoOverdue-' + esc(it.id) + '">⏰ 마감 지남</span>';
    if (isBig3) meta += '<span class="todo-big3-tag">🔥 오늘 꼭!</span>';
    if (it.status === 'deferred') meta += '<span class="todo-status-note">→ 내일로 넘김</span>';
    if (it.status === 'cancelled') meta += '<span class="todo-status-note">✕ 취소</span>';
    return '<li class="' + cls + '" data-todo="' + esc(it.id) + '" data-pri="' + it.priority + '" data-status="' + it.status + '" data-due="' + it.dueType + '">' +
      '<button type="button" class="todo-status st-' + it.status + '" data-todo-act="cycle" aria-label="상태 ' + st.sym + ' ' + st.label + ' — 누르면 ' + next.sym + ' ' + next.label + '" title="' + st.sym + ' ' + st.label + ' (누르면 ' + next.label + ')"><span aria-hidden="true">' + st.sym + '</span></button>' +
      '<button type="button" class="todo-main" data-todo-act="edit" aria-label="할 일 편집 — ' + esc(it.text) + '">' +
        '<span class="todo-line">' +
          '<span class="todo-pri pri-' + it.priority + '" title="' + esc(pri.desc) + '">' + pri.emoji + ' ' + it.priority + ' ' + esc(pri.chip) + '</span>' +
          (rank ? '<span class="todo-rank">' + rank + '</span>' : '') +
          '<span class="todo-text">' + esc(it.text) + '</span>' +
        '</span>' +
        (meta ? '<span class="todo-meta">' + meta + '</span>' : '') +
      '</button>' +
      '<button type="button" class="todo-del" data-todo-act="del" aria-label="할 일 삭제" title="삭제">🗑</button>' +
    '</li>';
  }
  function todoListHTML(list, now) {
    if (!list.length) return '<p class="todo-empty" id="todoEmpty">아직 할 일이 없어요. 오늘 꼭 해야 할 일을 한 줄로 적어 보세요.</p>';
    var sorted = todoSort(list);
    var openList = sorted.filter(function (t) { return t.status === 'todo'; });
    var bigIds = openList.slice(0, 3).map(function (t) { return t.id; });
    var counters = {}, html = '', big3HeaderDone = !bigIds.length, restHeaderDone = false;
    sorted.forEach(function (it) {
      var isBig = bigIds.indexOf(it.id) >= 0;
      if (!big3HeaderDone && isBig) { html += '<li class="todo-sep big3-sep" aria-hidden="true">🔥 오늘 꼭! Big 3</li>'; big3HeaderDone = true; }
      if (!isBig && !restHeaderDone && bigIds.length) { html += '<li class="todo-sep rest-sep" aria-hidden="true">' + (it.status === 'todo' ? '나머지 할 일' : '완료 · 이월 · 취소') + '</li>'; restHeaderDone = true; }
      var rank = '';
      if (it.status === 'todo') { counters[it.priority] = (counters[it.priority] || 0) + 1; rank = it.priority + counters[it.priority]; }
      html += todoItemHTML(it, rank, isBig, now);
    });
    return '<ul class="todo-list" id="todoList">' + html + '</ul>';
  }
  function todoCardHTML() {
    var today = dateKey();
    var list = getTodos(today);
    var yKey = dateKey(dateAdd(new Date(), -1));
    var yLeft = getTodos(yKey).filter(function (t) { return t.status === 'todo'; });
    var open = todosOpenPref();
    var openCount = list.filter(function (t) { return t.status === 'todo'; }).length;
    var doneCount = list.filter(function (t) { return t.status === 'done'; }).length;
    var h = '<section class="todo-card' + (open ? ' open' : '') + '" id="todoCard">' +
      '<button type="button" class="todo-head" id="todoToggle" aria-expanded="' + open + '" aria-label="오늘 잊지 않을 일 ' + (open ? '접기' : '펼치기') + '">' +
        '<span class="todo-head-l"><span class="todo-ico">✅</span><b>오늘 잊지 않을 일</b><em class="todo-count" id="todoCount">(' + openCount + ')</em>' +
          '<span class="todo-head-hint">프랭클린 · 아이젠하워 우선순위</span></span>' +
        '<span class="todo-caret" id="todoCaret" aria-hidden="true">' + (open ? '▾' : '▸') + '</span>' +
      '</button>';
    if (open) {
      h += '<div class="todo-body" id="todoBody">';
      if (yLeft.length) h += '<button type="button" class="btn btn-soft btn-sm todo-carry" id="todoCarryBtn">↩️ 어제 남은 할 일 ' + yLeft.length + '개 오늘로 가져오기</button>';
      h += todoAddFormHTML();
      h += todoListHTML(list, new Date());
      h += '<div class="todo-foot"><span class="todo-remain" id="todoRemain">' + (list.length ? ('미완료 ' + openCount + '개 · 완료 ' + doneCount + '개') : '') + '</span>' +
        '<button type="button" class="btn btn-soft btn-sm todo-night" id="todoNightBtn">🌙 밤 1분 정리</button></div>';
      h += '</div>';
    }
    h += '</section>';
    return h;
  }

  function bindTodoEvents() {
    var tg = $('#todoToggle');
    if (tg) tg.addEventListener('click', function () { saveTodosOpen(!todosOpenPref()); renderSchedule(); });
    var ti = $('#todoInput');
    if (ti) {
      ti.addEventListener('input', function () { todoAdd.text = ti.value; });
      ti.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); addTodoFromInput(); } });
      if (focusTodoInput) { focusTodoInput = false; try { ti.focus(); } catch (e) {} }
    }
    var ta = $('#todoAddBtn'); if (ta) ta.addEventListener('click', addTodoFromInput);
    $$('.todo-pri-chip').forEach(function (b) {
      b.addEventListener('click', function () {
        todoAdd.pri = b.dataset.todoPri;
        $$('.todo-pri-chip').forEach(function (x) { var on = x.dataset.todoPri === todoAdd.pri; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      });
    });
    var ds = $('#todoDueSel');
    if (ds) ds.addEventListener('change', function () {
      todoAdd.dueType = ds.value;
      var tb = $('#todoTimeBtn'), dr = $('#todoDateRow');
      if (tb) tb.hidden = todoAdd.dueType !== 'today';
      if (dr) dr.hidden = todoAdd.dueType !== 'date';
    });
    var tb = $('#todoTimeBtn');
    if (tb) tb.addEventListener('click', function () {
      var init = todoAdd.dueTime ? parseHM(todoAdd.dueTime) : 18 * 60;
      openTimePicker(init, function (mins) {
        todoAdd.dueTime = fmtHM(mins);
        var b2 = $('#todoTimeBtn'); if (b2) b2.textContent = '🕐 ' + todoAdd.dueTime + '까지';
      }, '⏰ 완료 시각 고르기');
    });
    var td = $('#todoAddDate');
    if (td) td.addEventListener('change', function () { todoAdd.dueDate = td.value; });
    var tc = $('#todoCarryBtn'); if (tc) tc.addEventListener('click', carryOverTodos);
    var tn = $('#todoNightBtn'); if (tn) tn.addEventListener('click', openNightReview);
    var listEl = $('#todoList');
    if (listEl) listEl.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-todo-act]'); if (!btn) return;
      var li = btn.closest('[data-todo]'); if (!li) return;
      var id = li.dataset.todo, act = btn.dataset.todoAct;
      if (act === 'cycle') cycleTodo(id);
      else if (act === 'del') delTodo(id);
      else if (act === 'edit') openTodoSheet(id);
    });
  }

  function addTodoFromInput() {
    var inp = $('#todoInput'); if (!inp) return;
    var text = String(inp.value || '').trim().slice(0, 60);
    if (!text) { try { inp.focus(); } catch (e) {} return; }
    var key = dateKey(), list = getTodos(key);
    var dueType = todoAdd.dueType, dueDate = '', dueTime = '';
    if (dueType === 'date') {
      dueDate = ($('#todoAddDate') ? $('#todoAddDate').value : todoAdd.dueDate) || '';
      if (!parseDateStr(dueDate)) { toast('기한 날짜를 골라 주세요', null, null, 1800); return; }
      if (dueDate === key) { dueType = 'today'; dueDate = ''; }
    }
    if (dueType === 'today') dueTime = todoAdd.dueTime || '';
    list.push({ id: uid('td'), text: text, done: false, status: 'todo', priority: todoAdd.pri, dueType: dueType, dueDate: dueDate, dueTime: dueTime, at: Date.now() });
    if (!saveTodos(key, list)) { notifySaveFail('할 일을 저장하지'); return; }
    todoAdd.text = ''; focusTodoInput = true;
    if (!todosOpenPref()) saveTodosOpen(true);
    renderSchedule();
    toast('✅ 할 일을 추가했어요 · ' + text, null, null, 1600);
  }
  function todoDeferredCopyDue(it) {
    if (it.dueType === 'today' || it.dueType === 'tomorrow' || it.dueType === 'none') return { dueType: 'today', dueDate: '', dueTime: it.dueTime || '' };
    if (it.dueType === 'date') {
      if (it.dueDate && it.dueDate <= dateKey()) return { dueType: 'today', dueDate: '', dueTime: '' };
      return { dueType: 'date', dueDate: it.dueDate, dueTime: '' };
    }
    return { dueType: it.dueType, dueDate: '', dueTime: '' };
  }
  function applyDefer(items, fromKey) {
    var tKey = dateKey(dateAdd(new Date(), 1));
    var tList = getTodos(tKey), n = 0;
    items.forEach(function (it) {
      if (!it || it.status === 'deferred' || it.status === 'cancelled') return;
      var d = todoDeferredCopyDue(it);
      it.status = 'deferred'; it.done = false; it.updatedAt = Date.now();
      if (!tList.some(function (x) { return x.carriedFrom === it.id && x.from === fromKey; })) {
        tList.push({ id: uid('td'), text: it.text, done: false, status: 'todo', priority: it.priority,
          dueType: d.dueType, dueDate: d.dueDate, dueTime: d.dueTime, at: Date.now(), from: fromKey, carriedFrom: it.id });
      }
      n++;
    });
    if (n) saveTodos(tKey, tList);
    return n;
  }
  function cycleTodo(id) {
    var key = dateKey(), list = getTodos(key), it = null;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) it = list[i];
    if (!it) return;
    var curIdx = TODO_STATUS_CYCLE.indexOf(it.status); if (curIdx < 0) curIdx = 0;
    var next = TODO_STATUS_CYCLE[(curIdx + 1) % TODO_STATUS_CYCLE.length];
    if (next === 'deferred') applyDefer([it], key);
    else { it.status = next; it.done = (next === 'done'); it.doneAt = next === 'done' ? Date.now() : 0; it.updatedAt = Date.now(); }
    if (!saveTodos(key, list)) { notifySaveFail('할 일 상태를 저장하지'); renderSchedule(); return; }
    renderSchedule();
    var label = next === 'done' ? '✓ 완료! ' : next === 'deferred' ? '→ 내일로 이월했어요 · ' : next === 'cancelled' ? '✕ 취소로 표시했어요 · ' : '○ 할 일로 되돌렸어요 · ';
    toast(label + it.text, null, null, 1800);
  }
  function delTodo(id) {
    var key = dateKey(), list = getTodos(key).filter(function (t) { return t.id !== id; });
    if (!saveTodos(key, list)) { notifySaveFail('할 일을 삭제하지'); return; }
    renderSchedule();
    toast('할 일을 지웠어요', null, null, 1400);
  }
  function carryOverTodos() {
    var yKey = dateKey(dateAdd(new Date(), -1)), tKey = dateKey();
    var yList = getTodos(yKey), left = yList.filter(function (t) { return t.status === 'todo'; });
    if (!left.length) return;
    var today = getTodos(tKey);
    left.forEach(function (t) {
      today.push({ id: uid('td'), text: t.text, done: false, status: 'todo', priority: t.priority,
        dueType: 'today', dueDate: '', dueTime: t.dueTime || '', at: Date.now(), from: yKey, carriedFrom: t.id });
    });
    if (!saveTodos(tKey, today)) { notifySaveFail('할 일을 가져오지'); return; }
    saveTodos(yKey, yList.filter(function (t) { return t.status !== 'todo'; }));
    if (!todosOpenPref()) saveTodosOpen(true);
    renderSchedule();
    toast('↩️ 어제 남은 할 일 ' + left.length + '개를 오늘로 가져왔어요', null, null, 2400);
  }
  function getReview(dateStr) { var r = store.get(K.review(dateStr || dateKey()), null); return (r && typeof r === 'object') ? r : null; }
  function saveReview(dateStr, memo, moved) { return store.set(K.review(dateStr || dateKey()), { memo: String(memo || '').slice(0, 80), moved: moved || 0, at: Date.now() }); }

  /* ---------- 🌙 밤 1분 정리 시트 ---------- */
  function openNightReview() {
    var tKey = dateKey();
    var list = getTodos(tKey);
    var targets = list.filter(function (t) { return t.status === 'todo' && (t.priority === 'A' || todoIsTodayDue(t)); });
    pushModal({
      id: 'nightreview',
      html: function () {
        var rows = targets.map(function (t) {
          var pri = TODO_PRI[t.priority];
          return '<div class="night-item" data-night-item="' + esc(t.id) + '"><span aria-hidden="true">' + pri.emoji + '</span><span>' + esc(t.text) + '</span></div>';
        }).join('');
        return '<div class="sheet-grip"></div>' +
          '<h2 class="sheet-title">🌙 밤 1분 정리</h2>' +
          '<p class="sheet-sub">안 끝난 <b>A등급</b>과 <b>오늘까지</b> 할 일을 내일로 넘기고, 오늘을 한 줄로 남겨요. (내일 체크리스트에 자동으로 들어가요)</p>' +
          '<div class="night-list" id="nightList">' + (rows || '<div class="night-empty">내일로 넘길 항목이 없어요. 그래도 오늘 회고는 남길 수 있어요.</div>') + '</div>' +
          '<label class="f-label" for="nightMemo">오늘 한 줄 회고</label>' +
          '<input type="text" id="nightMemo" class="f-input f-sm" maxlength="80" placeholder="예) 수학 2장 끝냄 · 내일은 아침에 시작!" value="" autocomplete="off">' +
          '<div class="sheet-actions" style="display:flex;gap:8px;margin-top:12px">' +
            '<button type="button" class="btn btn-ghost" style="flex:1" data-mclose="1">닫기</button>' +
            '<button type="button" class="btn btn-primary" style="flex:1.4" id="nightDoBtn">' + (targets.length ? ('→ 내일로 보내기 (' + targets.length + ') · 저장') : '🌙 회고 저장') + '</button>' +
          '</div>';
      },
      bind: function (root) {
        var btn = $('#nightDoBtn', root);
        if (btn) btn.addEventListener('click', function () {
          var memoEl = $('#nightMemo', root);
          var memo = memoEl ? String(memoEl.value || '').trim().slice(0, 80) : '';
          if (!targets.length && !memo) { toast('내일로 보낼 항목도, 회고 메모도 비어 있어요', null, null, 2000); return; }
          var cur = getTodos(tKey);
          var ids = {}; targets.forEach(function (t) { ids[t.id] = 1; });
          var pick = cur.filter(function (t) { return ids[t.id] && t.status === 'todo'; });
          var moved = applyDefer(pick, tKey);
          if (!saveTodos(tKey, cur)) { notifySaveFail('밤 정리를 저장하지'); return; }
          if (!saveReview(tKey, memo, moved)) { notifySaveFail('회고를 저장하지'); return; }
          popModal();
          renderSchedule();
          toast('🌙 밤 정리 완료 · ' + moved + '개 내일로' + (memo ? ' · 회고 저장' : ''), null, null, 2400);
        });
      }
    });
  }

  /* ---------- 체크리스트 항목 편집 시트 ---------- */
  function openTodoSheet(id) {
    var key = dateKey(), list = getTodos(key), it = null;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) it = list[i];
    if (!it) return;
    var st = { text: it.text, priority: it.priority, dueType: it.dueType, dueDate: it.dueDate || dateKey(dateAdd(new Date(), 1)), dueTime: it.dueTime || '', err: '' };
    function timeBtnTxt() { return st.dueTime ? ('🕐 ' + st.dueTime + '까지') : '🕐 시각 선택'; }
    pushModal({
      id: 'todoedit',
      html: function () {
        var priBtns = TODO_PRI_ORDER.map(function (p) {
          var m = TODO_PRI[p];
          return '<button type="button" data-tepri="' + p + '" class="' + (st.priority === p ? 'on' : '') + '" aria-pressed="' + (st.priority === p) + '"><span>' + m.emoji + '</span><span><b>' + p + '</b> · ' + esc(m.name) + '</span></button>';
        }).join('');
        var dueBtns = TODO_DUE_ORDER.map(function (d) {
          return '<button type="button" data-tedue="' + d + '" class="' + (st.dueType === d ? 'on' : '') + '" aria-pressed="' + (st.dueType === d) + '">' + TODO_DUE_LABEL[d] + '</button>';
        }).join('');
        return '<div class="sheet-grip"></div>' +
          '<h2 class="sheet-title">✏️ 할 일 편집</h2>' +
          '<p class="sheet-sub">우선순위와 기한을 바꾸면 오늘 목록이 프랭클린·아이젠하워 순서로 자동 정렬돼요.</p>' +
          '<label class="f-label" for="todoEditText">할 일</label>' +
          '<input type="text" id="todoEditText" class="f-input f-sm" maxlength="60" value="' + esc(st.text) + '" autocomplete="off">' +
          '<div class="f-label">우선순위</div>' +
          '<div class="todo-edit-pri" id="todoEditPri">' + priBtns + '</div>' +
          '<div class="f-label">기한 유형</div>' +
          '<div class="todo-edit-due" id="todoEditDue">' + dueBtns + '</div>' +
          '<div class="todo-edit-extra" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">' +
            (st.dueType === 'today' ? '<button type="button" class="todo-time-btn" id="todoEditTimeBtn" style="flex:1">' + timeBtnTxt() + '</button>' : '') +
            (st.dueType === 'date' ? '<input type="date" id="todoEditDate" class="f-input f-sm" style="flex:1;min-height:40px" value="' + esc(st.dueDate) + '" aria-label="기한 날짜">' : '') +
          '</div>' +
          '<div class="edit-err" id="todoEditErr" role="alert">' + esc(st.err) + '</div>' +
          '<div class="sheet-actions" style="display:flex;gap:8px;margin-top:12px">' +
            '<button type="button" class="btn btn-danger-soft" style="flex:1" id="todoEditDel">🗑 삭제</button>' +
            '<button type="button" class="btn btn-ghost" style="flex:1" data-mclose="1">취소</button>' +
            '<button type="button" class="btn btn-primary" style="flex:1.3" id="todoEditSave">저장</button>' +
          '</div>';
      },
      bind: function (root) {
        var txt = $('#todoEditText', root);
        if (txt) txt.addEventListener('input', function () { st.text = txt.value; });
        $$('[data-tepri]', root).forEach(function (b) { b.addEventListener('click', function () { st.priority = b.dataset.tepri; refreshModal(); }); });
        $$('[data-tedue]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            st.dueType = b.dataset.tedue;
            if (st.dueType !== 'today' && st.dueType !== 'date') { st.dueTime = ''; }
            refreshModal();
          });
        });
        var tb = $('#todoEditTimeBtn', root);
        if (tb) tb.addEventListener('click', function () {
          var init = st.dueTime ? parseHM(st.dueTime) : 18 * 60;
          openTimePicker(init, function (mins) { st.dueTime = fmtHM(mins); }, '⏰ 완료 시각 고르기');
        });
        var dt = $('#todoEditDate', root);
        if (dt) dt.addEventListener('change', function () { st.dueDate = dt.value; });
        var del = $('#todoEditDel', root);
        if (del) del.addEventListener('click', function () { popModal(); delTodo(id); });
        var sv = $('#todoEditSave', root);
        if (sv) sv.addEventListener('click', function () {
          var t = String((txt ? txt.value : st.text) || '').trim().slice(0, 60);
          if (!t) { st.err = '할 일 내용을 적어 주세요'; refreshModal(); return; }
          var dueType = st.dueType, dueDate = '', dueTime = '';
          if (dueType === 'date') {
            dueDate = (dt ? dt.value : st.dueDate) || '';
            if (!parseDateStr(dueDate)) { st.err = '기한 날짜를 골라 주세요'; refreshModal(); return; }
            if (dueDate === key) { dueType = 'today'; dueDate = ''; }
          }
          if (dueType === 'today') dueTime = st.dueTime || '';
          var cur = getTodos(key), found = null;
          for (var k = 0; k < cur.length; k++) if (cur[k].id === id) found = cur[k];
          if (!found) { popModal(); toast('이미 지운 할 일이에요', null, null, 1800); renderSchedule(); return; }
          found.text = t; found.priority = st.priority; found.dueType = dueType; found.dueDate = dueDate; found.dueTime = dueTime; found.updatedAt = Date.now();
          if (!saveTodos(key, cur)) { st.err = '저장 공간이 부족해 저장하지 못했어요'; refreshModal(); return; }
          popModal(); renderSchedule();
          toast('✏️ 할 일을 고쳤어요 · ' + t, null, null, 1600);
        });
      }
    });
  }

  /* ───────────── 🎯 목표 · 빈 시간 자동 채우기 ───────────── */
  var GOAL_UNITS = ['페이지', '단원', '권', '시간', '개'];
  var GOAL_UNIT_MIN = { '페이지': 6.7, '단원': 45, '권': 90, '시간': 60, '개': 15 };
  function getGoals() {
    var saved = store.get(K.goals, null);
    var arr = (saved && Array.isArray(saved.goals)) ? saved.goals : [];
    var out = [];
    arr.forEach(function (g) {
      if (!g || typeof g !== 'object' || !String(g.title || '').trim()) return;
      out.push({
        id: String(g.id || uid('goal')), title: String(g.title).trim().slice(0, 24),
        tag: TAG_MAP[g.tag] ? g.tag : (TAG_MAP['생활'] ? '생활' : TAGS[0].name),
        start: String(g.start || ''), end: String(g.end || ''),
        amount: +g.amount || 0, unit: GOAL_UNITS.indexOf(g.unit) >= 0 ? g.unit : '페이지',
        dailyMin: +g.dailyMin || 0,
        days: Array.isArray(g.days) ? g.days.filter(function (d) { return d >= 0 && d <= 6; }) : [0, 1, 2, 3, 4, 5, 6],
        buffer: clamp(+g.buffer || 0, 0, 100), createdAt: +g.createdAt || 0
      });
    });
    return out;
  }
  function saveGoals(list) { return store.set(K.goals, { version: 1, goals: list }); }
  function goalStudyDates(g) {
    var s = parseDateStr(g.start), e = parseDateStr(g.end);
    if (!s || !e || e < s) return [];
    var out = [], d = s, guard = 0, days = g.days || [];
    while (d <= e && guard++ < 2000) { if (days.indexOf(d.getDay()) >= 0) out.push(dateKey(d)); d = dateAdd(d, 1); }
    return out;
  }
  function goalQuota(g) {
    var days = goalStudyDates(g).length;
    var amount = Math.max(0, +g.amount || 0);
    var buffer = clamp(+g.buffer || 0, 0, 100);
    var eff = amount * (1 + buffer / 100);
    var out = { days: days, ok: false, calc: '', perTxt: '', dailyMin: 0, eff: eff };
    if (!days || amount <= 0) return out;
    var unitMin = g.unit === '시간' ? 60 : (GOAL_UNIT_MIN[g.unit] || 30);
    var per = eff / days;
    var dailyMin = +g.dailyMin > 0 ? Math.round(+g.dailyMin) : Math.max(10, Math.round((eff * unitMin / days) / 5) * 5);
    var perTxt, sessionMin;
    if (g.unit === '시간') {
      var tm = Math.round(eff * 60 / days);
      perTxt = '하루 ' + fmtDur(tm);
      sessionMin = tm;
    } else if (per >= 1) {
      var q = Math.round(per * 10) / 10;
      perTxt = '하루 ' + q + g.unit;
      sessionMin = Math.round(per * unitMin);
    } else {
      var every = Math.max(2, Math.round(1 / per));
      perTxt = every + '일에 1' + g.unit;
      sessionMin = Math.round(unitMin);
    }
    var calc = amount + g.unit + (buffer ? (' + 여유 ' + buffer + '%') : '') + ' ÷ ' + days + '일 = ' + perTxt + (g.unit === '시간' ? '' : (' (약 ' + fmtDur(sessionMin) + ')'));
    out.ok = true; out.calc = calc; out.perTxt = perTxt; out.dailyMin = dailyMin; out.sessionMin = sessionMin;
    return out;
  }
  function autoFillPreview(mode, date) {
    mode = mode || S.mode;
    var today = date || new Date(), todayStr = dateKey(today), dow = today.getDay();
    var sched = getSched(mode);
    var fixed = sched.filter(function (b) { return !!b.fixed; }).map(function (b) { return Object.assign({}, b); })
      .sort(function (a, b) { return a.start - b.start; });
    var winStart = 8 * 60, winEnd = 20 * 60;
    if (sched.length) {
      var mn = 1440, mx = 0;
      sched.forEach(function (b) {
        if (b.start < mn) mn = b.start;
        if (b.dur < 300) { var e = Math.min(1440, blockEnd(b)); if (e > mx) mx = e; }
      });
      winStart = clamp(Math.floor(mn / 5) * 5, 0, 1439);
      if (!mx) mx = Math.min(1440, winStart + 720);
      winEnd = clamp(Math.round(mx / 5) * 5, winStart + 30, 1320);
      if (mx > 1320) winEnd = Math.min(1440, Math.round(mx / 5) * 5);
    }
    var windows = [], cur = winStart;
    fixed.forEach(function (b) {
      var s = Math.max(winStart, b.start), e = Math.min(winEnd, blockEnd(b));
      if (e <= cur) return;
      if (s > cur) windows.push({ s: cur, e: s });
      cur = Math.max(cur, e);
    });
    if (cur < winEnd) windows.push({ s: cur, e: winEnd });
    var goals = getGoals().filter(function (g) {
      return parseDateStr(g.start) && parseDateStr(g.end) && g.start <= todayStr && todayStr <= g.end && g.days.indexOf(dow) >= 0;
    }).map(function (g) { return { g: g, q: goalQuota(g) }; }).filter(function (x) { return x.q.ok && x.q.dailyMin > 0; })
      .sort(function (a, b) { return a.g.end < b.g.end ? -1 : a.g.end > b.g.end ? 1 : (a.g.createdAt - b.g.createdAt); });
    var placements = [];
    var queue = goals.map(function (x) { return { g: x.g, q: x.q, remain: x.q.dailyMin }; });
    for (var wi = 0; wi < windows.length && queue.length; wi++) {
      var w = windows[wi], t = w.s;
      while (queue.length && t < w.e) {
        var cg = queue[0], avail = w.e - t;
        if (avail < 15) break;
        var dur = Math.min(cg.remain, Math.floor(avail / 5) * 5);
        if (dur < 10) break;
        placements.push({ kind: 'goal', goalId: cg.g.id, title: cg.g.title, tag: cg.g.tag, start: t, dur: dur });
        t += dur; cg.remain -= dur;
        if (cg.remain <= 0) queue.shift();
        if (t >= w.e) break;
        var br = Math.min(10, w.e - t);
        if (br >= 5 && (queue.length || cg.remain > 0)) { placements.push({ kind: 'break', title: '☕ 휴식', tag: '생활', start: t, dur: br }); t += br; }
      }
    }
    placements.sort(function (a, b) { return a.start - b.start; });
    var goalMin = 0; placements.forEach(function (p) { if (p.kind === 'goal') goalMin += p.dur; });
    return { fixed: fixed, windows: windows, placements: placements, goals: goals, goalMin: goalMin, winStart: winStart, winEnd: winEnd, date: todayStr };
  }
  function autoFillBuildSched(mode, date) {
    mode = mode || S.mode;
    var pv = autoFillPreview(mode, date);
    var out = pv.fixed.map(function (b) { return Object.assign({}, b); });
    var gmap = {}; getGoals().forEach(function (g) { gmap[g.id] = g; });
    pv.placements.forEach(function (p) {
      if (p.kind === 'break') {
        out.push({ id: uid('auto'), start: p.start, dur: p.dur, title: '☕ 휴식', tag: p.tag, link: '', memo: '', fixed: false });
      } else {
        var g = gmap[p.goalId], q = g ? goalQuota(g) : null;
        out.push({ id: uid('auto'), start: p.start, dur: p.dur, title: ('🎯 ' + p.title).slice(0, 40), tag: p.tag, link: '', memo: q && q.ok ? q.perTxt : '', fixed: false, goalId: p.goalId });
      }
    });
    out.sort(function (a, b) { return a.start - b.start; });
    return { sched: out, preview: pv };
  }
  function applyAutoFill(mode) {
    mode = mode || S.mode;
    var built = autoFillBuildSched(mode);
    if (!built.preview.placements.length) { toast('먼저 목표를 추가하거나 고정 일정을 확인해 주세요', null, null, 2400); return false; }
    return commitSchedule(mode, built.sched, '목표로 빈 시간을 자동으로 채웠어요', 'kid');
  }
  function daySetText(days) {
    if (!days || !days.length) return '';
    if (days.length === 7) return '매일';
    if (days.length === 5 && [1, 2, 3, 4, 5].every(function (d) { return days.indexOf(d) >= 0; })) return '월~금';
    return [1, 2, 3, 4, 5, 6, 0].filter(function (d) { return days.indexOf(d) >= 0; }).map(function (d) { return WK_SHORT[d]; }).join('');
  }
  function openGoalsSheet() {
    var st = { editId: '', confirmDelId: '', err: '', form: null };
    function defaultForm() {
      var t = new Date();
      return { title: '', tag: TAG_MAP['수학'] ? '수학' : TAGS[0].name, start: dateKey(t), end: dateKey(dateAdd(t, 19)), amount: 20, unit: '페이지', dailyMin: 0, buffer: 0, days: [0, 1, 2, 3, 4, 5, 6] };
    }
    st.form = defaultForm();
    function syncForm(root) {
      var f = st.form, el;
      el = $('#goalTitle', root); if (el) f.title = el.value;
      el = $('#goalTag', root); if (el) f.tag = el.value;
      el = $('#goalStart', root); if (el) f.start = el.value;
      el = $('#goalEnd', root); if (el) f.end = el.value;
      el = $('#goalAmount', root); if (el) f.amount = +el.value || 0;
      el = $('#goalUnit', root); if (el) f.unit = el.value;
      el = $('#goalDailyMin', root); if (el) f.dailyMin = +el.value || 0;
      el = $('#goalBuffer', root); if (el) f.buffer = clamp(+el.value || 0, 0, 100);
      return f;
    }
    function calcLive(root) {
      var f = syncForm(root);
      var q = goalQuota(f);
      var el = $('#goalCalc', root);
      if (el) el.textContent = q.ok ? q.calc : '기간·분량·공부 요일을 채우면 하루 할당량을 계산해 드려요.';
      var qd = $('#goalDays', root);
      if (qd) $$('.goal-day', qd).forEach(function (b) { b.classList.toggle('on', f.days.indexOf(+b.dataset.dow) >= 0); });
    }
    function previewHTML(pv) {
      if (!pv.goals.length) return '<p class="stats-empty" id="goalPreviewEmpty">오늘(이 요일)에 할당된 활성 목표가 없어요. 위에서 목표를 추가하면 오늘 빈 시간에 자동으로 배치해 드려요.</p>';
      var events = [];
      pv.fixed.forEach(function (b) { events.push({ k: 'fixed', b: b }); });
      pv.placements.forEach(function (p) { events.push({ k: p.kind, p: p }); });
      events.sort(function (a, b) { var sa = a.k === 'fixed' ? a.b.start : a.p.start; var sb = b.k === 'fixed' ? b.b.start : b.p.start; return sa - sb; });
      var h = '<div class="gf-sum" id="goalPreviewSum">🔒 고정 ' + pv.fixed.length + '개 유지 · 새로 채울 블록 <b>' + pv.placements.length + '개</b> · 공부 ' + fmtDur(pv.goalMin) + '</div><ul class="gf-list" id="goalPreview">';
      events.forEach(function (ev) {
        if (ev.k === 'fixed') {
          var b = ev.b, tg = tagOf(b.tag);
          h += '<li class="gf-item fixed" data-kind="fixed" style="--tc:' + tg.color + '"><span class="gf-time">' + fmtHM(b.start) + '–' + fmtEnd(blockEnd(b)) + '</span><span class="gf-badge">🔒 고정</span><span class="gf-title">' + esc(b.title) + '</span><b class="gf-dur">' + fmtDur(b.dur) + '</b></li>';
        } else if (ev.k === 'break') {
          h += '<li class="gf-item brk" data-kind="break"><span class="gf-time">' + fmtHM(ev.p.start) + '–' + fmtEnd(ev.p.start + ev.p.dur) + '</span><span class="gf-title">☕ 휴식</span><b class="gf-dur">' + fmtDur(ev.p.dur) + '</b></li>';
        } else {
          var tg2 = tagOf(ev.p.tag);
          h += '<li class="gf-item goal" data-kind="goal" style="--tc:' + tg2.color + '"><span class="gf-time">' + fmtHM(ev.p.start) + '–' + fmtEnd(ev.p.start + ev.p.dur) + '</span><span class="gf-badge">🎯 ' + esc(tg2.emoji + ' ' + ev.p.tag) + '</span><span class="gf-title">' + esc(ev.p.title) + '</span><b class="gf-dur">' + fmtDur(ev.p.dur) + '</b></li>';
        }
      });
      h += '</ul>';
      return h;
    }
    function render() {
      var goals = getGoals();
      var goalRows = goals.map(function (g) {
        var q = goalQuota(g), tg = tagOf(g.tag);
        var sd = parseDateStr(g.start), ed = parseDateStr(g.end);
        var h = '<div class="goal-card" data-goal="' + esc(g.id) + '">' +
          '<div class="goal-top"><span class="chip tag-chip" style="--tc:' + tg.color + '">' + tg.emoji + ' ' + esc(g.tag) + '</span><b class="goal-title">' + esc(g.title) + '</b></div>' +
          '<div class="goal-meta">' + (sd ? (sd.getMonth() + 1) + '/' + sd.getDate() : '?') + '–' + (ed ? (ed.getMonth() + 1) + '/' + ed.getDate() : '?') + ' · ' + (q.days || 0) + '일 공부(' + daySetText(g.days) + ')' + (g.buffer ? ' · 여유 ' + g.buffer + '%' : '') + '</div>' +
          '<div class="goal-calc">' + (q.ok ? esc(q.calc) : '기간·분량을 다시 확인해 주세요') + '</div>' +
          '<div class="set-btns"><button type="button" class="btn btn-ghost btn-sm" data-goaledit="' + esc(g.id) + '">✏️ 수정</button>' +
            '<button type="button" class="btn btn-danger-soft btn-sm" data-goaldel="' + esc(g.id) + '">🗑 삭제</button></div>';
        if (st.confirmDelId === g.id) h += '<div class="cat-confirm"><p>‘' + esc(g.title) + '’ 목표를 지울까요?</p><div class="set-btns"><button type="button" class="btn btn-danger-soft btn-sm" data-goaldelok="' + esc(g.id) + '">삭제</button><button type="button" class="btn btn-ghost btn-sm" data-goaldelcancel="1">취소</button></div></div>';
        h += '</div>';
        return h;
      }).join('') || '<p class="stats-empty" id="goalEmpty">아직 목표가 없어요. 아래에서 첫 목표를 추가해 보세요.</p>';
      var f = st.form, editing = !!st.editId;
      var tagOpts = TAGS.map(function (t) { return '<option value="' + esc(t.name) + '"' + (f.tag === t.name ? ' selected' : '') + '>' + esc(t.emoji + ' ' + t.name) + '</option>'; }).join('');
      var unitOpts = GOAL_UNITS.map(function (u) { return '<option value="' + u + '"' + (f.unit === u ? ' selected' : '') + '>' + u + '</option>'; }).join('');
      var dayBtns = [1, 2, 3, 4, 5, 6, 0].map(function (d) {
        return '<button type="button" class="goal-day' + (f.days.indexOf(d) >= 0 ? ' on' : '') + '" data-dow="' + d + '" aria-pressed="' + (f.days.indexOf(d) >= 0) + '">' + WK_SHORT[d] + '</button>';
      }).join('');
      var q0 = goalQuota(f);
      var pv = autoFillPreview(S.mode);
      return '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title">🎯 목표 · 자동 채우기</h2>' +
        '<p class="sheet-sub">기간과 분량을 넣으면 하루 할당량을 알려 주고, 🔒 고정 일정은 그대로 둔 채 남은 빈 시간에 오늘의 목표를 휴식과 함께 자동으로 채워 줘요.</p>' +
        '<div class="goal-form" id="goalForm">' +
          '<b>' + (editing ? '✏️ 목표 수정' : '＋ 새 목표 추가') + '</b>' +
          '<div class="goal-row2">' +
            '<input class="f-input f-sm" id="goalTitle" type="text" maxlength="24" placeholder="예) 초3 수학 문제집" value="' + esc(f.title) + '" aria-label="목표 이름">' +
            '<select class="f-input f-sm" id="goalTag" aria-label="목표 과목">' + tagOpts + '</select>' +
          '</div>' +
          '<div class="goal-row3">' +
            '<label class="goal-mini">시작<input class="f-input f-sm" id="goalStart" type="date" value="' + esc(f.start) + '"></label>' +
            '<label class="goal-mini">마감<input class="f-input f-sm" id="goalEnd" type="date" value="' + esc(f.end) + '"></label>' +
          '</div>' +
          '<div class="goal-row3">' +
            '<label class="goal-mini">총 분량<input class="f-input f-sm" id="goalAmount" type="number" inputmode="numeric" min="1" value="' + esc(f.amount) + '"></label>' +
            '<label class="goal-mini">단위<select class="f-input f-sm" id="goalUnit">' + unitOpts + '</select></label>' +
          '</div>' +
          '<div class="goal-row3">' +
            '<label class="goal-mini">1일 예상 시간(분)<input class="f-input f-sm" id="goalDailyMin" type="number" inputmode="numeric" min="0" step="5" placeholder="자동" value="' + (f.dailyMin ? esc(f.dailyMin) : '') + '"></label>' +
            '<label class="goal-mini">복습·여유 버퍼(%)<input class="f-input f-sm" id="goalBuffer" type="number" inputmode="numeric" min="0" max="100" step="5" value="' + esc(f.buffer) + '"></label>' +
          '</div>' +
          '<div class="goal-days-wrap"><span class="goal-days-label">공부 요일</span>' +
            '<div class="goal-days" id="goalDays">' + dayBtns + '</div>' +
            '<div class="goal-quick"><button type="button" class="btn btn-ghost btn-sm" id="goalDaysAll">매일</button><button type="button" class="btn btn-ghost btn-sm" id="goalDaysWeek">월~금</button></div>' +
          '</div>' +
          '<div class="goal-calc-live" id="goalCalc" aria-live="polite">' + esc(q0.ok ? q0.calc : '기간·분량·공부 요일을 채우면 하루 할당량을 계산해 드려요.') + '</div>' +
          '<div class="edit-err" id="goalErr" role="alert">' + esc(st.err) + '</div>' +
          '<div class="sheet-actions">' +
            (editing ? '<button type="button" class="btn btn-ghost" id="goalCancel">취소</button>' : '') +
            '<button type="button" class="btn btn-primary" id="goalSave">' + (editing ? '저장' : '＋ 목표 추가') + '</button>' +
          '</div>' +
        '</div>' +
        '<div class="stats-sec-title" style="margin-top:14px"><span>📋 내 목표</span><em>' + goals.length + '개</em></div>' +
        '<div class="goal-list" id="goalList">' + goalRows + '</div>' +
        '<div class="stats-sec-title" style="margin-top:14px"><span>🪄 오늘 빈 시간 자동 채우기 미리보기</span><em>' + esc(fmtMD(pv.date)) + ' · ' + fmtHM(pv.winStart) + '–' + fmtEnd(pv.winEnd) + '</em></div>' +
        '<p class="goal-note">🔒 고정 일정은 절대 건드리지 않아요. 남은 빈 시간에 활성 목표를 10분 휴식과 함께 차례로 배치했어요.</p>' +
        '<div class="gf-wrap" id="goalPreviewWrap">' + previewHTML(pv) + '</div>' +
        '<button type="button" class="btn btn-primary btn-big btn-block" id="goalApply"' + (pv.placements.length ? '' : ' disabled') + '>🪄 이대로 채우기</button>' +
        '<p class="privacy-note" style="margin-top:6px">적용하면 지금 유동 블록이 미리보기대로 바뀌고 이전 일정은 ‘↩️ 되돌리기’에 저장돼요. 적용 후에도 드래그·수정·삭제는 자유롭게 할 수 있어요.</p>' +
        '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:8px">닫기</button>';
    }
    function saveGoal(root) {
      var f = syncForm(root);
      f.title = String(f.title || '').trim().slice(0, 24);
      f.tag = TAG_MAP[f.tag] ? f.tag : TAGS[0].name;
      if (!f.title) { st.err = '목표 이름을 적어 주세요'; refreshModal(); return; }
      if (!parseDateStr(f.start) || !parseDateStr(f.end)) { st.err = '시작일과 마감일을 골라 주세요'; refreshModal(); return; }
      if (f.end < f.start) { st.err = '마감일이 시작일보다 빨라요'; refreshModal(); return; }
      if (!(f.amount > 0)) { st.err = '총 분량을 1 이상 적어 주세요'; refreshModal(); return; }
      if (!f.days.length) { st.err = '공부 요일을 하나 이상 골라 주세요'; refreshModal(); return; }
      if (!goalQuota(f).ok) { st.err = '기간 안에 공부할 날이 없어요 — 날짜나 요일을 확인해 주세요'; refreshModal(); return; }
      var list = getGoals();
      var obj = { id: st.editId || uid('goal'), title: f.title, tag: f.tag, start: f.start, end: f.end, amount: f.amount, unit: f.unit, dailyMin: f.dailyMin || 0, days: f.days.slice(), buffer: f.buffer || 0, createdAt: Date.now() };
      if (st.editId) {
        for (var i = 0; i < list.length; i++) if (list[i].id === st.editId) { obj.createdAt = list[i].createdAt || Date.now(); list[i] = obj; }
      } else list.push(obj);
      if (!saveGoals(list)) { st.err = '저장 공간이 부족해 목표를 저장하지 못했어요'; refreshModal(); return; }
      var wasEdit = !!st.editId;
      st.editId = ''; st.err = ''; st.form = defaultForm();
      refreshModal();
      toast((wasEdit ? '🎯 목표를 수정했어요' : '🎯 목표를 추가했어요') + ' · ' + goalQuota(obj).perTxt, null, null, 2400);
    }
    pushModal({
      id: 'goals', cls: 'goals-sheet', html: render,
      bind: function (root) {
        ['goalTitle', 'goalAmount', 'goalDailyMin', 'goalBuffer', 'goalStart', 'goalEnd'].forEach(function (id) {
          var el = $('#' + id, root); if (el) el.addEventListener('input', function () { calcLive(root); });
        });
        ['goalTag', 'goalUnit'].forEach(function (id) {
          var el = $('#' + id, root); if (el) el.addEventListener('change', function () { calcLive(root); });
        });
        $$('#goalDays .goal-day', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var f = syncForm(root), d = +b.dataset.dow, i = f.days.indexOf(d);
            if (i >= 0) f.days.splice(i, 1); else f.days.push(d);
            calcLive(root);
          });
        });
        var all = $('#goalDaysAll', root);
        if (all) all.addEventListener('click', function () { syncForm(root).days = [0, 1, 2, 3, 4, 5, 6]; calcLive(root); });
        var wk = $('#goalDaysWeek', root);
        if (wk) wk.addEventListener('click', function () { syncForm(root).days = [1, 2, 3, 4, 5]; calcLive(root); });
        var gs = $('#goalSave', root); if (gs) gs.addEventListener('click', function () { saveGoal(root); });
        var gc = $('#goalCancel', root); if (gc) gc.addEventListener('click', function () { st.editId = ''; st.form = defaultForm(); st.err = ''; refreshModal(); });
        $$('[data-goaledit]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var id = b.dataset.goaledit, g = null;
            getGoals().forEach(function (x) { if (x.id === id) g = x; });
            if (!g) return;
            st.editId = id; st.confirmDelId = ''; st.err = '';
            st.form = { title: g.title, tag: g.tag, start: g.start, end: g.end, amount: g.amount, unit: g.unit, dailyMin: g.dailyMin || 0, buffer: g.buffer || 0, days: g.days.slice() };
            refreshModal();
          });
        });
        $$('[data-goaldel]', root).forEach(function (b) { b.addEventListener('click', function () { st.confirmDelId = b.dataset.goaldel; st.editId = ''; st.form = defaultForm(); st.err = ''; refreshModal(); }); });
        $$('[data-goaldelok]', root).forEach(function (b) {
          b.addEventListener('click', function () {
            var id = b.dataset.goaldelok, gone = null;
            var list = getGoals().filter(function (g) { if (g.id === id) { gone = g; return false; } return true; });
            if (!saveGoals(list)) { st.err = '저장 공간이 부족해 삭제하지 못했어요'; refreshModal(); return; }
            st.confirmDelId = ''; st.err = '';
            refreshModal();
            toast('🗑 목표를 삭제했어요' + (gone ? ' · ' + gone.title : ''), null, null, 2000);
          });
        });
        $$('[data-goaldelcancel]', root).forEach(function (b) { b.addEventListener('click', function () { st.confirmDelId = ''; refreshModal(); }); });
        var ga = $('#goalApply', root);
        if (ga) ga.addEventListener('click', function () {
          if (ga.disabled) return;
          popModal();
          applyAutoFill(S.mode);
        });
      }
    });
  }

  /* ───────────── 📅 오늘 헤더의 캘린더 시트 (날짜 선택 · 예약 빠른 이동) ───────────── */
  function openCalendarSheet() {
    var nowD = new Date();
    var st = { y: nowD.getFullYear(), m: nowD.getMonth(), sel: dateKey(nowD), err: '' };
    function render() {
      var dr = getDateRules(), wr = getWeekdayRules();
      var y = st.y, m = st.m;
      var first = new Date(y, m, 1), startDow = first.getDay(), days = new Date(y, m + 1, 0).getDate();
      var todayK = dateKey(new Date());
      var ddByDate = {}; getDdays().forEach(function (d) { ddByDate[d.date] = d; });
      var h = '<div class="sheet-grip"></div><h2 class="sheet-title">📅 캘린더</h2>' +
        '<p class="sheet-sub">날짜를 눌러 그날의 일과 예약을 확인하고 바로 바꿀 수 있어요.</p>';
      h += '<div class="cal-box"><div class="cal-head"><b>' + y + '년 ' + (m + 1) + '월</b><div class="cal-nav"><button type="button" id="gcalPrev" aria-label="이전 달">‹</button><button type="button" id="gcalNext" aria-label="다음 달">›</button></div></div><div class="cal-grid">';
      ['일', '월', '화', '수', '목', '금', '토'].forEach(function (d) { h += '<span class="cal-dow">' + d + '</span>'; });
      for (var i = 0; i < startDow; i++) h += '<span class="cal-cell empty"></span>';
      for (var d = 1; d <= days; d++) {
        var k = y + '-' + pad(m + 1) + '-' + pad(d);
        var rs = dr[k] && setById(dr[k]) ? setById(dr[k]) : null;
        var dd = ddByDate[k];
        var dot = rs ? rs.emoji : (dd ? dd.emoji : '');
        var cls = 'cal-cell' + (k === todayK ? ' today' : '') + (k === st.sel ? ' sel' : '') + (rs ? ' reserved' : '');
        h += '<button type="button" class="' + cls + '" data-gcaldate="' + k + '" aria-label="' + (m + 1) + '월 ' + d + '일' + (rs ? ' · ' + esc(rs.name) + ' 예약' : '') + (dd ? ' · ' + esc(dd.title) + ' ' + ddayLabelOf(dd.date) : '') + '"><span>' + d + '</span>' + (dot ? '<span class="cal-dot">' + esc(dot) + '</span>' : '') + '</button>';
      }
      h += '</div></div>';
      var nextReserved = Object.keys(dr).filter(function (k) { return k > todayK && setById(dr[k]); }).sort()[0];
      h += '<div class="cal-quick" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">' +
        '<button type="button" class="btn btn-ghost btn-sm" id="gcalToday">오늘</button>' +
        '<button type="button" class="btn btn-ghost btn-sm" id="gcalTomorrow">내일</button>' +
        (nextReserved ? '<button type="button" class="btn btn-soft btn-sm" id="gcalNextRes">📌 다음 예약 ' + fmtMD(nextReserved) + '</button>' : '') +
        '</div>';
      var sel = st.sel, sd = new Date(sel + 'T12:00:00'), wd = WK_SHORT[sd.getDay()];
      var curRule = (dr[sel] && setById(dr[sel])) ? dr[sel] : '';
      var wkRule = (!curRule && wr[String(sd.getDay())] && setById(wr[String(sd.getDay())])) ? wr[String(sd.getDay())] : '';
      var eff = curRule ? setById(curRule) : (wkRule ? setById(wkRule) : null);
      var dd2 = ddByDate[sel];
      h += '<div class="date-detail" id="gcalDetail"><b>📅 ' + (sd.getMonth() + 1) + '월 ' + sd.getDate() + '일 (' + wd + ')' + (sel === todayK ? ' · 오늘' : '') + '</b>';
      h += '<p class="privacy-note" style="margin:0 0 8px">' + (curRule ? ('📌 날짜 예약: ' + eff.emoji + ' ' + esc(eff.name)) : (wkRule ? ('🗓 요일 규칙: ' + eff.emoji + ' ' + esc(eff.name)) : '예약·요일 규칙 없음 — 직접 고른 세트로 열려요')) + (dd2 ? (' · ' + dd2.emoji + ' ' + esc(dd2.title) + ' ' + ddayLabelOf(dd2.date)) : '') + '</p>';
      h += '<select id="gcalSetSel" aria-label="이 날짜에 열 세트 예약">' +
        '<option value="">예약 없음 (요일 규칙·직접 선택대로)</option>' +
        SETS.map(function (s) { return '<option value="' + esc(s.id) + '"' + (curRule === s.id ? ' selected' : '') + '>' + esc(s.emoji + ' ' + s.name) + ' 로 예약</option>'; }).join('') + '</select>';
      h += '<div class="set-btns" style="display:flex;gap:6px">' +
        '<button type="button" class="btn btn-soft btn-sm" style="flex:1" id="gcalOpenSets">📌 날짜별 예약 관리</button>' +
        (curRule ? '<button type="button" class="btn btn-ghost btn-sm" id="gcalClear">예약 해제</button>' : '') +
        '</div></div>';
      h += '<div class="edit-err" id="gcalErr" role="alert">' + esc(st.err) + '</div>';
      h += '<button type="button" class="btn btn-ghost btn-block" data-mclose="1" style="margin-top:10px">닫기</button>';
      return h;
    }
    function setSel(k) { st.sel = k; st.y = +k.slice(0, 4); st.m = +k.slice(5, 7) - 1; st.err = ''; refreshModal(); }
    function setRule(val) {
      var dr = getDateRules();
      if (val && setById(val)) dr[st.sel] = val; else delete dr[st.sel];
      if (!store.set(K.dateRules, dr)) { st.err = '날짜 예약을 저장하지 못했어요'; refreshModal(); return; }
      applyRuleMode(new Date(), true);
      refreshModal();
      var s = val ? setById(val) : null;
      toast(s ? (fmtMD(st.sel) + ' → ' + s.emoji + ' ' + s.name + ' 예약했어요') : '날짜 예약을 해제했어요', null, null, 2200);
    }
    pushModal({
      id: 'gcal', cls: 'gcal-sheet', html: render,
      bind: function (root) {
        $$('[data-gcaldate]', root).forEach(function (b) { b.addEventListener('click', function () { st.sel = b.dataset.gcaldate; st.err = ''; refreshModal(); }); });
        var p = $('#gcalPrev', root); if (p) p.addEventListener('click', function () { st.m--; if (st.m < 0) { st.m = 11; st.y--; } refreshModal(); });
        var n = $('#gcalNext', root); if (n) n.addEventListener('click', function () { st.m++; if (st.m > 11) { st.m = 0; st.y++; } refreshModal(); });
        var td = $('#gcalToday', root); if (td) td.addEventListener('click', function () { setSel(dateKey(new Date())); });
        var tm = $('#gcalTomorrow', root); if (tm) tm.addEventListener('click', function () { setSel(dateKey(dateAdd(new Date(), 1))); });
        var nr = $('#gcalNextRes', root);
        if (nr) nr.addEventListener('click', function () { var dr = getDateRules(); var keys = Object.keys(dr).filter(function (k) { return k > dateKey() && setById(dr[k]); }).sort(); if (keys[0]) setSel(keys[0]); });
        var selEl = $('#gcalSetSel', root); if (selEl) selEl.addEventListener('change', function () { setRule(selEl.value); });
        var cl = $('#gcalClear', root); if (cl) cl.addEventListener('click', function () { setRule(''); });
        var os = $('#gcalOpenSets', root); if (os) os.addEventListener('click', function () { popModal(); openSetsSheet('date'); });
      }
    });
  }

  /* ══════════════════════════ v13.4: 알람 · 스케줄 퀵 제어 시트 ══════════════════════════ */
  function acRequestApply(mode, scope, dateStr) {
    var needGate = ACTL.lockWithGate && mode !== 'normal' && !guardianUnlocked();
    var run = function () { setAlarmControl(mode, scope, dateStr); };
    if (needGate) {
      openGate(mode === 'pause' ? '스케줄 일시중지는 보호자 확인 뒤 바꿀 수 있어요' : '알람 소리 끄기는 보호자 확인 뒤 바꿀 수 있어요', run);
    } else run();
  }
  function onAcGateToggle() {
    if (ACTL.lockWithGate) {
      var off = function () {
        ACTL.lockWithGate = false; saveAlarmControl();
        paintAlarmQuickBtn(); refreshModal();
        toast('무음·중지 보호자 확인을 껐어요', null, null, 2400);
      };
      if (!guardianUnlocked()) { openGate('보호자 확인 설정을 바꾸려면 보호자 확인이 필요해요', off); return; }
      off();
      return;
    }
    ACTL.lockWithGate = true; saveAlarmControl();
    paintAlarmQuickBtn(); refreshModal();
    toast('이제 무음·중지로 바꿀 때 보호자 확인을 거쳐요', null, null, 2600);
  }
  function acScopeBtnHTML(mode, scope, label) {
    var on = ACTL.mode === mode && ACTL.scope === scope;
    return '<button type="button" class="ac-scope' + (on ? ' active' : '') + '" data-ac-mode="' + mode + '" data-ac-scope="' + scope + '" aria-pressed="' + on + '">' + label + '</button>';
  }
  function acModeCardHTML(mode, iconName, title, desc, periodsHTML, extraHTML) {
    var on = ACTL.mode === mode;
    return '<div class="ac-mode-card' + (on ? ' active expanded' : '') + '" data-ac-card="' + mode + '">' +
      '<button type="button" class="ac-mode-head" data-ac-mode="' + mode + '" role="radio" aria-checked="' + on + '" aria-expanded="' + on + '">' +
        '<span class="ac-mode-ico" aria-hidden="true">' + uiIco(iconName) + '</span>' +
        '<span class="ac-mode-main"><b>' + title + '</b><small>' + desc + '</small></span>' +
        '<span class="ac-mode-mark" aria-hidden="true">' + (on ? uiIco('check') : '') + '</span>' +
      '</button>' +
      (on ? ('<div class="ac-periods" role="group" aria-label="' + title + ' 기간">' + periodsHTML + '</div>' + (extraHTML || '')) : '') +
    '</div>';
  }
  function renderAlarmControlHTML() {
    var st = ACTL.mode;
    var statusIco = st === 'pause' ? 'pauseBars' : (st === 'mute' ? 'bellOff' : 'bellCheck');
    var statusTitle = st === 'normal' ? '정상 작동 중' : (st === 'mute' ? '알람 소리만 꺼 둠' : '쉬는 날 · 스케줄 일시중지 중');
    var statusSub = st === 'normal' ? '스케줄·타이머·소리·진동·꺼진 화면 알람이 모두 켜져 있어요' : acPeriodText();
    var mutePeriods = acScopeBtnHTML('mute', 'block', '지금 블록만') + acScopeBtnHTML('mute', 'today', '오늘 하루') + acScopeBtnHTML('mute', 'manual', '직접 다시 켤 때까지');
    var minDate = dateKey();
    var dateVal = acSheetDate || (ACTL.mode === 'pause' && ACTL.scope === 'date' ? acEndDate() : minDate);
    if (dateVal < minDate) dateVal = minDate;
    var pausePeriods = acScopeBtnHTML('pause', 'today', '오늘 하루 쉬기') + acScopeBtnHTML('pause', 'tomorrow', '내일까지 쉬기') + acScopeBtnHTML('pause', 'manual', '직접 다시 켤 때까지');
    var pauseExtra = '<div class="ac-date-row">' +
        '<label for="acDateInput">날짜 지정 <small>여행·아픈 날</small></label>' +
        '<div class="ac-date-ctl"><input type="date" id="acDateInput" min="' + minDate + '" value="' + esc(dateVal) + '" aria-label="쉬는 날 마지막 날짜">' +
        '<button type="button" class="ac-date-apply' + (ACTL.mode === 'pause' && ACTL.scope === 'date' ? ' active' : '') + '" data-ac-mode="pause" data-ac-scope="date" id="acDateApply">이 날까지 쉬기</button></div></div>';
    var lockOn = ACTL.lockWithGate;
    var nativeOk = !!(window.HaruNativeAlarm && typeof window.HaruNativeAlarm.openSheet === 'function');
    return '<div class="sheet-grip"></div>' +
      '<h2 class="sheet-title ac-sheet-title"><span class="ac-title-ico" aria-hidden="true">' + uiIco('bell') + '</span>알람 · 스케줄 퀵 제어</h2>' +
      '<p class="sheet-sub">급할 때는 1탭으로 끄고, 여유 있을 땐 오늘이나 날짜를 정해 통째로 쉬어요.</p>' +
      '<div class="ac-status ac-status-' + st + '" id="acStatus">' +
        '<span class="ac-status-ico" aria-hidden="true">' + uiIco(statusIco) + '</span>' +
        '<span class="ac-status-main"><b id="acStatusTitle">' + statusTitle + '</b><small id="acStatusSub">' + esc(statusSub) + '</small></span>' +
        (st !== 'normal' ? '<button type="button" class="ac-resume-btn" id="acResumeBtn">' + uiIco('reset') + '<span>다시 켜기</span></button>' : '') +
      '</div>' +
      '<div class="ac-modes" role="radiogroup" aria-label="알람·스케줄 상태">' +
        acModeCardHTML('normal', 'bellCheck', '정상', '스케줄·타이머·소리·진동·꺼진 화면 알람 모두 작동', '', '') +
        acModeCardHTML('mute', 'bellOff', '알람 소리만 끔', '스케줄·타이머는 그대로, 소리·진동·예약 알람만 조용히', mutePeriods, '') +
        acModeCardHTML('pause', 'pauseBars', '스케줄 일시중지', '쉬는 날 — 알람·잔소리·진행 알림·통계 감점까지 모두 멈춰요', pausePeriods, pauseExtra) +
      '</div>' +
      '<div class="ac-opt-row">' +
        '<div class="ac-opt-main"><b>' + uiIco('shield') + '<span>무음·중지 바꿀 때 보호자 확인</span></b><small>' + (lockOn ? '켜짐 · 바꿀 때 보호자 확인(간단한 곱셈)을 거쳐요' : '꺼짐 · 급할 때 1탭으로 바로 바꿔요') + '</small></div>' +
        '<button type="button" class="switch ac-gate-sw' + (lockOn ? ' on' : '') + '" id="acGateToggle" role="switch" aria-checked="' + lockOn + '" aria-label="무음·중지 바꿀 때 보호자 확인"><span></span></button>' +
      '</div>' +
      '<button type="button" class="ac-native-row" id="acNativeRow">' +
        '<span class="ac-native-ico" aria-hidden="true">' + uiIco('phone') + '</span>' +
        '<span class="ac-native-main"><b>앱 알람 권한·예약·테스트 설정</b><small>' + (nativeOk ? '알림·정확한 알람·배터리 권한과 예약 상태를 확인해요' : '안드로이드 앱(APK)에서 열 수 있어요') + '</small></span>' +
        '<span class="ac-native-chev" aria-hidden="true">' + uiIco('chevron') + '</span>' +
      '</button>' +
      '<button type="button" class="btn btn-ghost btn-block ac-close-btn" data-mclose="1">닫기</button>';
  }
  function bindAlarmControlSheet(root) {
    $$('[data-ac-mode]', root).forEach(function (b) {
      b.addEventListener('click', function () {
        var mode = b.dataset.acMode, scope = b.dataset.acScope || '';
        if (!scope) {
          if (mode === 'normal') acRequestApply('normal');
          else if (mode === 'mute') acRequestApply('mute', 'today');
          else if (mode === 'pause') acRequestApply('pause', 'today');
        } else if (scope === 'date') {
          var inp = $('#acDateInput', root);
          var v = inp ? inp.value : acSheetDate;
          if (!v) { toast('쉬는 날 마지막 날짜를 골라 주세요', null, null, 2200); return; }
          if (v < dateKey()) { toast('오늘이나 그 이후 날짜를 골라 주세요', null, null, 2400); return; }
          acSheetDate = v;
          acRequestApply('pause', 'date', v);
        } else {
          acRequestApply(mode, scope);
        }
      });
    });
    var di = $('#acDateInput', root);
    if (di) di.addEventListener('change', function () { acSheetDate = di.value || dateKey(); });
    var rb = $('#acResumeBtn', root);
    if (rb) rb.addEventListener('click', function () { acRequestApply('normal'); });
    var gt = $('#acGateToggle', root);
    if (gt) gt.addEventListener('click', onAcGateToggle);
    var nr = $('#acNativeRow', root);
    if (nr) nr.addEventListener('click', function () {
      if (window.HaruNativeAlarm && typeof window.HaruNativeAlarm.openSheet === 'function') {
        popModal();
        setTimeout(function () { try { window.HaruNativeAlarm.openSheet(); } catch (e) {} }, 40);
      } else toast('앱 알람 설정은 안드로이드 앱(APK)에서 열 수 있어요', null, null, 2600);
    });
  }
  function openAlarmControlSheet() {
    acSheetDate = (ACTL.mode === 'pause' && ACTL.scope === 'date') ? acEndDate() : dateKey();
    pushModal({ id: 'alarmctl', cls: 'ac-sheet', html: renderAlarmControlHTML, bind: bindAlarmControlSheet });
  }

  window.HB = {
    version: '2.11.4', data: D, S: S, FAM: FAM, UI: UI,
    undoCount: undoCount,
    get settings() { return settings; },
    /* v12: 커스텀 시간 선택기(hbTimePicker) · 백업 내보내기/불러오기 */
    openTimePicker: openTimePicker, fmtKoHM: fmtKoHM, nativeTtsPlugin: nativeTtsPlugin, stopAudio: stopAudio,
    setEditStart: function (hm) {
      var p = parseHM(hm); if (p == null) return false;
      var b = document.getElementById('editStart'); if (!b) return false;
      b.value = fmtHM(p); b.dataset.hm = fmtHM(p);
      try { b.dispatchEvent(new Event('input', { bubbles: true })); b.dispatchEvent(new Event('change', { bubbles: true })); } catch (e) {}
      return true;
    },
    collectHbStorage: collectHbStorage, buildBackup: buildBackupObj, parseBackupText: parseBackupText,
    applyBackupData: applyBackupData, openBackupSheet: openBackupSheet,
    /* v11: 52종 말투 팩 */
    getVoicePacks: function () { return VP; },
    selectedPackId: selectedPackId, selectedPack: selectedPack, activeTone: activeTone,
    openVoicePackSheet: openVoicePackSheet, saveNagPack: saveNagPack, voiceConfig: voiceConfig,
    pickVoiceFor: pickVoiceFor, packPhrase: packPhrase,
    /* v13.3: 내 목소리(직접 녹음) 슬롯 */
    getCustomVoices: getCustomVoices, saveCustomVoices: saveCustomVoices, selectedCustomVoiceId: selectedCustomVoiceId,
    openCustomVoiceSheet: openCustomVoiceSheet, deleteCustomVoice: deleteCustomVoice, customVoiceRecCount: customVoiceRecCount,
    customEmojis: CUSTOM_VOICE_EMOJIS,
    getSched: getSched, saveSched: saveSched, getLog: getLog, getTimer: getTimer,
    buildSnap: buildSnap, currentInfo: currentInfo, computeTimer: computeTimer, timerCmd: timerCmd,
    famHostStart: famHostStart, famJoin: famJoin, famHostStop: famHostStop, famSend: famSend,
    checkAlarms: checkAlarms, fireAlarm: fireAlarm, speak: speak,
    switchTab: switchTab, switchMode: switchMode, openGate: openGate, openEditSheet: openEditSheet,
    openTimerPopup: openTimerPopup, openSetsSheet: openSetsSheet, centerSpotlight: centerSpotlight,
    getSets: getSets, getWeekdayRules: getWeekdayRules, getDateRules: getDateRules, ruleForDate: ruleForDate,
    topTimerState: topTimerState, modeSource: function () { return S.modeSource; },
    standShiftNow: function () { applyStandShift(false); },
    navState: function () { return { depth: navDepth, skip: navSkip, layers: navLayers(), rootExitAt: rootExitAt, modals: modalStack.length, tab: S.tab, view: S.view }; },
    get wake() { return wakeLockObj; },
    /* v9 */
    openStatsSheet: openStatsSheet, statsRange: statsRange, statsStreak: statsStreak,
    getCats: getCats, addCat: addCat, updateCat: updateCat, deleteCat: deleteCat, openCatsSheet: openCatsSheet,
    openDdaySheet: openDdaySheet, getDdays: getDdays, ddayLabelOf: ddayLabelOf,
    getTodos: getTodos, saveTodos: saveTodos, todoSort: todoSort, cycleTodo: cycleTodo, openTodoSheet: openTodoSheet,
    openNightReview: openNightReview, openCalendarSheet: openCalendarSheet, renderEdit: renderEdit,
    hideShowTodo: function (open) { saveTodosOpen(!!open); if (S.tab === 'schedule') renderSchedule(); },
    getReview: getReview,
    addTodo: function (text, opts) {
      opts = opts || {}; var k = dateKey(), l = getTodos(k), it = normTodo(Object.assign({ id: uid('td'), text: String(text || ''), status: 'todo', priority: 'B', dueType: 'none', at: Date.now() }, opts));
      if (!it) return false; l.push(it); return saveTodos(k, l);
    },
    openGoalsSheet: openGoalsSheet, getGoals: getGoals, goalQuota: goalQuota, autoFillPreview: autoFillPreview, applyAutoFill: applyAutoFill,
    /* v13.4: 알람 · 스케줄 퀵 제어 */
    getAlarmControl: function () { return Object.assign({}, ACTL); },
    setAlarmControl: setAlarmControl, resumeAlarmControl: resumeAlarmControl, openAlarmControlSheet: openAlarmControlSheet,
    acStateLabel: acStateLabel, acPeriodText: acPeriodText, acPaused: acPaused, acMuted: acMuted, acUntilShort: acUntilShort, acEndDate: acEndDate,
    getPausedDates: getPausedDates, isPausedDate: isPausedDate, acBlockEndMs: acBlockEndMs
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
