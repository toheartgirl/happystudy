/* ⏰ 잔소리 스케줄러 — 네이티브(안드로이드 앱) 전용 알람 브리지
   · window.Capacitor.isNativePlatform() 이 참이고 HaruAlarm 플러그인이 있을 때만 동작한다.
   · 일반 브라우저(PWA)에서는 아무 것도 하지 않는다(버튼 숨김 그대로, 오류 0).
   · 일정·설정이 바뀌면 오늘/내일 블록의 [5분 전 · 정시 · 끝] 알람을 계산해
     Capacitor 플러그인 HaruAlarm.syncScheduleAlarms 로 네이티브 AlarmManager에 등록한다.
   · 부모 목소리 녹음(IndexedDB)은 base64로 HaruAlarm.saveVoiceClip 에 미러링해
     WebView가 꺼져 있어도 AlarmReceiver가 직접 재생할 수 있게 한다. */
(function () {
  'use strict';

  var plugin = null;
  /* v12: 원격 URL(server.url)로 여는 Capacitor WebView 에서는 window.Capacitor(native-bridge)가
     페이지 스크립트보다 늦게 주입될 수 있다. 즉시 return 하지 않고 250ms 간격 최대 5초 + 이벤트로 재확인한다. */
  function findNativePlugin() {
    var C = window.Capacitor;
    var native = !!(C && typeof C.isNativePlatform === 'function' && C.isNativePlatform());
    if (!native) return null;
    try {
      if (C.Plugins && C.Plugins.HaruAlarm) return C.Plugins.HaruAlarm;
      if (typeof C.registerPlugin === 'function') return C.registerPlugin('HaruAlarm') || null;
    } catch (e) {}
    return null;
  }

  var MAX_NATIVE_ALARMS = 64;
  var K_RECS = 'hb:recs:v1';
  var K_CUSTOM = 'hb:customphrases:v1';
  var K_MIRROR = 'hb:native:mirror:v1';
  var K_PACK = 'hb:nagPack';  // v11: 52종 말투 팩 선택 id
  var K_CUSTOM_VOICE = 'hb:nagCustomVoice';      // v13.3: 선택한 내 목소리 id
  var K_CUSTOM_VOICES = 'hb:customVoices:v1';    // v13.3: 내 목소리 슬롯 목록
  var K_ALARM_CTL = 'hb:alarmControl:v1';        // v13.4: 알람·스케줄 퀵 제어 상태
  var STAGE_IDX = { before: 0, start: 1, late: 2, done: 3 };
  var WK = ['일', '월', '화', '수', '목', '금', '토'];

  /* ───────────── 작은 도우미 ───────────── */
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function dateKeyOf(d) { d = d || new Date(); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function hb() { return window.HB || null; }
  function hbData() { var H = hb(); return (H && H.data) ? H.data : (window.HB_DATA || null); }
  function readJSON(key, dflt) {
    try { var v = localStorage.getItem(key); return v == null ? dflt : JSON.parse(v); }
    catch (e) { return dflt; }
  }
  function recsMap() { var r = readJSON(K_RECS, {}); return (r && typeof r === 'object') ? r : {}; }
  function recFingerprint(info) { return (info && info.sec ? info.sec : 0) + ':' + (info && info.at ? info.at : 0); }

  /* ───────────── 문구 고르기 (app.js 와 같은 규칙) ───────────── */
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
  function phraseFor(tone, cat, stage, task) {
    var D = hbData(); if (!D) return '';
    var cm = readJSON(K_CUSTOM, {});
    var k = tone + '|' + cat + '|' + stage;
    if (cm && cm[k]) return cm[k];
    // v11: 52종 말투 팩 — app.js 와 같은 규칙(단계·날짜 seed 로 2문장 중 하나, {task} 치환)
    if (typeof tone === 'string' && tone.indexOf('pack:') === 0) {
      var VP = window.HB_VOICE_PACKS || null;
      var pack = selectedPack();
      if (VP && pack && ('pack:' + pack.id) === tone) {
        var catName = '';
        try { catName = (D.CAT_MAP && D.CAT_MAP[cat] && D.CAT_MAP[cat].name) || ''; } catch (e) {}
        return VP.line(pack, STAGE_IDX[stage], { task: task || catName || '공부', catId: cat, label: catName }, pack.id + '|' + cat + '|' + stage + '|' + dateKeyOf(new Date()));
      }
    }
    var p = D.PHRASES && D.PHRASES[tone] && D.PHRASES[tone][cat];
    var idx = STAGE_IDX[stage];
    if (p && p[idx]) return p[idx];
    // v13.3: 내 목소리(custom:<id>) — 고친 문구가 없으면 지금 기본 말투의 문장을 그대로 빌려 쓴다
    if (typeof tone === 'string' && tone.indexOf('custom:') === 0) {
      var H = hb(); var base = (H && H.settings && H.settings.tone) || 'coach';
      var bp = D.PHRASES && D.PHRASES[base] && D.PHRASES[base][cat];
      return (bp && bp[idx]) || '';
    }
    return '';
  }
  function finishLine(tone, block, cat) {
    var D = hbData(); if (!D) return '';
    if (typeof tone === 'string' && tone.indexOf('pack:') === 0) {
      var VP = window.HB_VOICE_PACKS || null;
      var pack = selectedPack();
      if (VP && pack && ('pack:' + pack.id) === tone) {
        var catName = '';
        try { catName = (D.CAT_MAP && D.CAT_MAP[cat] && D.CAT_MAP[cat].name) || ''; } catch (e) {}
        return VP.line(pack, 3, { task: block ? block.title : '', catId: cat || '', label: catName }, pack.id + '|' + (cat || '') + '|done|' + dateKeyOf(new Date()));
      }
    }
    if (typeof tone === 'string' && tone.indexOf('custom:') === 0) {
      var H = hb(); var base = (H && H.settings && H.settings.tone) || 'coach';
      return (D.FINISH_LINES && (D.FINISH_LINES[base] || D.FINISH_LINES.coach)) || '시간이 다 됐어요! 스스로 완료 체크해 볼까요?';
    }
    return (D.FINISH_LINES && D.FINISH_LINES[tone]) || '시간이 다 됐어요! 스스로 완료 체크해 볼까요?';
  }
  function selectedPack() {
    var VP = window.HB_VOICE_PACKS || null; if (!VP) return null;
    var v = readJSON(K_PACK, null);
    if (v && typeof v === 'object') v = v.id || null;
    return (v && VP.get(v)) ? VP.get(v) : null;
  }
  /* v13.3: 내 목소리(직접 녹음) 슬롯 선택 id — hb:customVoices:v1 에 실제로 있는 것만 */
  function selectedCustomVoice() {
    var v = readJSON(K_CUSTOM_VOICE, null);
    if (v && typeof v === 'object') v = v.id || null;
    if (!v) return null;
    var list = readJSON(K_CUSTOM_VOICES, []);
    if (!Array.isArray(list)) return null;
    for (var i = 0; i < list.length; i++) if (list[i] && String(list[i].id) === String(v)) return list[i];
    return null;
  }

  /* v13.4: mute(알람 소리만 끔) / pause(스케줄 일시중지) 중이면 예약 알람을 모두 비운다.
     빈 목록을 syncScheduleAlarms 로 보내면 네이티브가 이전에 걸어 둔 알람을 전부 취소한다. */
  function alarmControlBlocking() {
    var a = readJSON(K_ALARM_CTL, null);
    if (!a || typeof a !== 'object') return '';
    if (a.mode !== 'mute' && a.mode !== 'pause') return '';
    if (a.until) { var u = Date.parse(a.until); if (isFinite(u) && Date.now() >= u) return ''; }
    return a.mode;
  }

  /* ───────────── 알람 목록 계산 (오늘 + 내일, 최대 64개) ───────────── */
  function buildSchedule() {
    var H = hb(); if (!H || typeof H.getSched !== 'function' || !H.S) return [];
    if (alarmControlBlocking()) return [];  // v13.4: 무음·일시중지 중에는 예약 알람 0개(→ cancelAll)
    var mode = H.S.mode || 'homeschool';
    var sched = [];
    try { sched = H.getSched(mode) || []; } catch (e) { sched = []; }
    if (!sched.length) return [];
    var st = H.settings || {};
    var tone = st.tone || 'coach';
    var pack = selectedPack();
    var custom = pack ? null : selectedCustomVoice();
    var voiceId = pack ? ('pack:' + pack.id) : (custom ? ('custom:' + custom.id) : tone);
    var recs = recsMap();
    var now = Date.now();
    // v13: 알람마다 말투의 언어·속도·높낮이를 실어 보낸다(네이티브 TTS 가 그대로 사용)
    var alarmLang = pack ? (pack.lang || 'ko-KR') : 'ko-KR';
    var alarmRate = 1.0, alarmPitch = 1.0;
    try {
      var vc0 = (typeof H.voiceConfig === 'function') ? H.voiceConfig(voiceId) : null;
      if (vc0) {
        if (vc0.lang) alarmLang = vc0.lang;
        if (typeof vc0.rate === 'number' && isFinite(vc0.rate)) alarmRate = vc0.rate;
        if (typeof vc0.pitch === 'number' && isFinite(vc0.pitch)) alarmPitch = vc0.pitch;
      }
    } catch (eVC) {}
    var out = [];
    for (var day = 0; day < 2; day++) {
      var base = new Date(); base.setHours(0, 0, 0, 0); base.setDate(base.getDate() + day);
      var baseMs = base.getTime();
      var dk = dateKeyOf(base);
      for (var i = 0; i < sched.length; i++) {
        var b = sched[i];
        if (!b || typeof b.start !== 'number' || typeof b.dur !== 'number') continue;
        var cat = catForBlock(b);
        var startMs = baseMs + b.start * 60000;
        var phases = [];
        if (st.autoAlarm !== false) {
          phases.push({
            phase: 'before', recStage: 'before', at: startMs - 5 * 60000,
            label: '5분 전 예고',
            title: '⏰ 5분 뒤 ' + b.title + ' 시작!',
            body: phraseFor(voiceId, cat, 'before', b.title)
          });
        }
        phases.push({
          phase: 'start', recStage: 'start', at: startMs,
          label: '정각 출동',
          title: '⏰ 지금 ' + b.title + ' 할 시간!',
          body: phraseFor(voiceId, cat, 'start', b.title)
        });
        if (b.dur >= 10) {
          phases.push({
            phase: 'end', recStage: 'done', at: startMs + b.dur * 60000,
            label: '완료 칭찬',
            title: '🎉 ' + b.title + ' 끝!',
            body: finishLine(voiceId, b, cat)
          });
        }
        for (var j = 0; j < phases.length; j++) {
          var ph = phases[j];
          if (ph.at <= now + 4000) continue;
          var vk = voiceId + '|' + cat + '|' + ph.recStage;
          out.push({
            id: mode + '|' + b.id + '|' + ph.phase + '|' + dk,
            slotKey: mode + '|' + b.id + '|' + ph.phase,
            triggerAtMs: ph.at,
            title: ph.title,
            body: ph.body || ph.title,
            voiceKey: recs[vk] ? vk : '',
            nagText: ph.body || ph.title,
            voice: voiceId,
            packId: pack ? pack.id : '',
            packName: pack ? pack.name : (custom ? (custom.name || '') : ''),
            packEmoji: pack ? pack.emoji : (custom ? (custom.emoji || '') : ''),
            voiceChip: pack ? (pack.voiceChip || '') : (custom ? '내 목소리' : ''),
            lang: alarmLang,
            rate: alarmRate,
            pitch: alarmPitch,
            label: ph.label || ''
          });
        }
      }
    }
    out.sort(function (a, b) { return a.triggerAtMs - b.triggerAtMs; });
    return out.slice(0, MAX_NATIVE_ALARMS);
  }

  function scheduleSignature(items) {
    var s = items.length + '';
    for (var i = 0; i < items.length; i++) s += '|' + items[i].id + '@' + items[i].triggerAtMs + ':' + items[i].voiceKey + ':' + (items[i].packId || '') + ':' + (items[i].body || '') + ':' + (items[i].lang || '');
    return s;
  }

  var lastSig = '';
  var lastResult = null;
  var lastSyncAt = 0;
  var syncPromise = null;

  function syncNow(force) {
    var items = buildSchedule();
    var sig = scheduleSignature(items);
    if (!force && sig === lastSig) return Promise.resolve(lastResult);
    lastSig = sig;
    if (syncPromise) {
      // 진행 중이면 끝난 뒤 최신 목록으로 한 번 더 맞춘다
      return syncPromise.then(function () { return syncNow(true); });
    }
    syncPromise = plugin.syncScheduleAlarms({ items: items }).then(function (res) {
      lastResult = res || null; lastSyncAt = Date.now(); syncPromise = null;
      renderIfOpen();
      return res;
    }).catch(function () {
      lastSig = ''; syncPromise = null; return null;
    });
    return syncPromise;
  }

  /* ───────────── 부모 목소리 녹음 미러링 (IndexedDB → filesDir/voices) ───────────── */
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
  function idbGet(key) {
    return idbOpen().then(function (db) {
      return new Promise(function (res, rej) {
        var tx = db.transaction('rec', 'readonly');
        var rq = tx.objectStore('rec').get(key);
        rq.onsuccess = function () { db.close(); res(rq.result || null); };
        rq.onerror = function () { db.close(); rej(rq.error); };
      });
    });
  }
  function blobToBase64(blob) {
    return new Promise(function (res, rej) {
      try {
        var fr = new FileReader();
        fr.onload = function () {
          var s = String(fr.result || '');
          var c = s.indexOf(',');
          res(c >= 0 ? s.slice(c + 1) : s);
        };
        fr.onerror = function () { rej(fr.error); };
        fr.readAsDataURL(blob);
      } catch (e) { rej(e); }
    });
  }

  var mirrorBusy = false;
  function syncVoices() {
    if (mirrorBusy) return;
    mirrorBusy = true;
    var recs = recsMap();
    var mir = readJSON(K_MIRROR, {});
    if (!mir || typeof mir !== 'object') mir = {};
    function saveMirror() { try { localStorage.setItem(K_MIRROR, JSON.stringify(mir)); } catch (e) {} }
    var keys = Object.keys(recs);
    // 삭제된 녹음은 네이티브에서도 지운다
    Object.keys(mir).forEach(function (k) {
      if (!recs[k]) {
        delete mir[k];
        try { plugin.deleteVoiceClip({ key: k }).catch(function () {}); } catch (e) {}
      }
    });
    var todo = keys.filter(function (k) { return mir[k] !== recFingerprint(recs[k]); });
    step();
    function step() {
      if (!todo.length) { saveMirror(); mirrorBusy = false; renderIfOpen(); return; }
      var k = todo.shift();
      idbGet(k).then(function (blob) {
        if (!blob) return step();
        return blobToBase64(blob).then(function (b64) {
          return plugin.saveVoiceClip({ key: k, base64: b64, mimeType: blob.type || 'audio/webm' }).then(function () {
            mir[k] = recFingerprint(recs[k]);
            saveMirror();
            step();
          });
        });
      }).catch(function () { step(); });
    }
  }

  /* ───────────── 시트 UI ───────────── */
  var status = { notifications: false, exactAlarm: false, batteryExempt: false, sdkInt: 0 };
  var sheetOpen = false;
  var root = null;
  var testMsg = '';
  var testMsgTimer = 0;
  /* v13.4.1: 2.10-ringer — 휴대폰 무음/진동 모드 존중 설정 */
  var ringer = { supported: false, known: false, respect: true, ringerMode: 'normal', alertMode: 'normal', busy: false, err: '' };

  function injectCss() {
    if (document.getElementById('hnStyle')) return;
    var css = '' +
      '.brand-tools{display:flex;align-items:center;gap:6px;flex:none}'+
      '.hn-head-btn{display:inline-flex;align-items:center;gap:4px;flex:none;font-family:var(--sans);font-size:12px;font-weight:700;line-height:1;' +
        'color:var(--brand-ink);background:var(--brand-soft);border:1px solid transparent;padding:8px 10px;border-radius:999px;cursor:pointer;white-space:nowrap;position:relative}' +
      '.hn-head-btn[hidden]{display:none}' +
      '.hn-head-btn:active{transform:scale(.97)}' +
      '.hn-head-btn.hn-warn::after{content:"";position:absolute;top:4px;right:4px;width:7px;height:7px;border-radius:50%;background:var(--danger);box-shadow:0 0 0 2px var(--brand-soft)}' +
      '.hn-root{position:fixed;inset:0;z-index:95;display:flex;align-items:flex-end;justify-content:center}' +
      '.hn-root[hidden]{display:none}' +
      '.hn-backdrop{position:absolute;inset:0;background:rgba(24,14,6,.5);backdrop-filter:blur(2px);animation:hnFade .18s ease}' +
      '@keyframes hnFade{from{opacity:0}to{opacity:1}}' +
      '.hn-sheet{position:relative;width:100%;max-width:560px;max-height:92dvh;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;' +
        'background:var(--card);color:var(--ink);border-radius:28px 28px 0 0;padding:10px 18px calc(20px + env(safe-area-inset-bottom));' +
        'box-shadow:0 -18px 50px -20px rgba(0,0,0,.5);animation:hnUp .26s cubic-bezier(.2,.9,.3,1)}' +
      '@keyframes hnUp{from{transform:translateY(44px);opacity:.6}to{transform:none;opacity:1}}' +
      '.hn-sub{font-size:13px;color:var(--ink-2);margin:4px 0 12px;line-height:1.55}' +
      '.hn-row{display:flex;align-items:center;gap:10px;padding:11px 12px;border:1px solid var(--line);border-radius:16px;background:var(--card-2);margin-top:8px}' +
      '.hn-row-ico{flex:none;width:34px;height:34px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:17px;background:var(--brand-soft)}' +
      '.hn-row-main{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}' +
      '.hn-row-main b{font-size:14px;font-weight:750;line-height:1.25}' +
      '.hn-row-main small{font-size:11.5px;color:var(--ink-3);line-height:1.35;overflow-wrap:anywhere}' +
      '.hn-badge{flex:none;font-size:11px;font-weight:800;padding:4px 8px;border-radius:999px;white-space:nowrap}' +
      '.hn-badge.ok{color:var(--green-ink);background:var(--green-soft)}' +
      '.hn-badge.no{color:var(--danger);background:var(--danger-soft)}' +
      '.hn-act{flex:none}' +
      '.hn-sum{margin-top:12px;padding:13px 14px;border-radius:18px;background:var(--brand-soft);color:var(--ink)}' +
      '.hn-sum-top{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}' +
      '.hn-sum-top b{font-size:15px;font-weight:800}' +
      '.hn-sync-at{font-size:11px;color:var(--ink-2)}' +
      '.hn-next{margin-top:6px;font-size:13px;line-height:1.45;color:var(--ink-2);overflow-wrap:anywhere}' +
      '.hn-next b{color:var(--ink)}' +
      '.hn-note{margin-top:6px;font-size:11.5px;line-height:1.45;color:var(--ink-2)}' +
      '.hn-test{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:14px}' +
      '.hn-test-ico{width:19px;height:19px;flex:none}' +
      '.hn-testmsg{min-height:18px;margin:8px 0 0;font-size:12.5px;line-height:1.45;color:var(--brand-ink);font-weight:650;text-align:center;overflow-wrap:anywhere}' +
      '.hn-voice{margin-top:10px;font-size:12px;color:var(--ink-2);line-height:1.45}' +
      '.hn-foot{display:flex;gap:8px;margin-top:12px}' +
      '.hn-foot .btn{flex:1}' +
      '.hn-toast{position:fixed;left:50%;bottom:calc(84px + env(safe-area-inset-bottom));transform:translateX(-50%);z-index:96;background:var(--ink);color:var(--card);font-size:13px;font-weight:650;padding:10px 16px;border-radius:999px;box-shadow:var(--shadow-lg);max-width:88vw;text-align:center;line-height:1.4}' +
      /* v13.4.1: 휴대폰 무음/진동 모드 따르기 토글 행 */
      '.hn-ringer-ico{color:var(--brand-ink)}' +
      '.hn-ringer-ico svg{width:20px;height:20px;display:block}' +
      '.hn-def{font-size:11px;font-weight:700;color:var(--ink-2);white-space:nowrap}' +
      '.hn-nw{white-space:nowrap}' +
      '.hn-mode-chip{display:inline-flex;align-items:center;padding:1px 7px;margin-right:2px;border-radius:999px;background:var(--brand-soft);color:var(--brand-ink);font-size:11px;font-weight:800;line-height:1.45;white-space:nowrap}' +
      '.hn-behavior{color:var(--ink);font-weight:800}' +
      '.hn-ringer-now b{font-size:inherit}' +
      '.hn-switch{flex:none;width:48px;height:44px;padding:0;border:0;background:transparent;position:relative;cursor:pointer}' +
      '.hn-switch::before{content:"";position:absolute;left:0;right:0;top:7px;bottom:7px;border-radius:999px;border:1.5px solid var(--ink-3);background:var(--ink-3);transition:background .18s,border-color .18s}' +
      '.hn-switch::after{content:"";position:absolute;top:10.5px;left:3px;width:23px;height:23px;border-radius:50%;background:var(--card);box-shadow:0 1px 3px rgba(0,0,0,.28);transition:transform .18s}' +
      '.hn-switch[aria-checked="true"]::before{background:var(--brand-ink);border-color:var(--brand-ink)}' +
      '.hn-switch[aria-checked="true"]::after{transform:translateX(19px)}' +
      '.hn-switch[disabled]{cursor:progress}' +
      '.hn-ringer-err{margin:6px 4px 0;font-size:11.5px;font-weight:700;color:var(--danger);line-height:1.4}' +
      '@media (max-width:360px){.hn-head-btn{font-size:11px;padding:7px 8px}}';
    var st = document.createElement('style');
    st.id = 'hnStyle';
    st.textContent = css;
    document.head.appendChild(st);
  }

  function fmtNext(ms) {
    if (!ms || ms <= 0) return '';
    var d = new Date(ms);
    var now = new Date();
    var dayTxt = dateKeyOf(d) === dateKeyOf(now) ? '오늘' : '내일';
    return dayTxt + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  function badgeHtml(ok) { return ok ? '<span class="hn-badge ok">✓ 켜짐</span>' : '<span class="hn-badge no">꺼짐</span>'; }

  /* ───────────── v13.4.1: 2.10-ringer — 휴대폰 무음/진동 모드 존중 ───────────── */
  function ringerSnap() { return [ringer.supported, ringer.respect, ringer.ringerMode, ringer.alertMode].join('|'); }
  function applyRinger(r) {
    if (!r || typeof r.respectRingerMode !== 'boolean') return false;
    ringer.supported = true; ringer.known = true;
    ringer.respect = !!r.respectRingerMode;
    if (r.ringerMode === 'normal' || r.ringerMode === 'vibrate' || r.ringerMode === 'silent') ringer.ringerMode = r.ringerMode;
    if (r.alertMode === 'alarm' || r.alertMode === 'normal' || r.alertMode === 'vibrate' || r.alertMode === 'silent') ringer.alertMode = r.alertMode;
    return true;
  }
  function refreshRinger() {
    if (!plugin) return Promise.resolve(ringer);
    var fn = null;
    try { fn = plugin.getRespectRingerMode; } catch (e) { fn = null; }
    if (typeof fn !== 'function') return Promise.resolve(ringer);
    var p = null;
    try { p = fn.call(plugin); } catch (e) { p = null; }
    if (!p || typeof p.then !== 'function') return Promise.resolve(ringer);
    var before = ringerSnap();
    return p.then(function (r) {
      if (applyRinger(r)) {
        if (ringerSnap() !== before) renderIfOpen();
      } else if (!ringer.supported) {
        ringer.known = true;
      }
      return ringer;
    }).catch(function () {
      // 구버전 APK(2.10-ringer 이전)에는 getRespectRingerMode 가 없다 — 오류 없이 조용히 건너뛴다(행 숨김)
      if (!ringer.supported) ringer.known = true;
      return ringer;
    });
  }
  function ringerModeText(rm) { return rm === 'silent' ? '무음' : rm === 'vibrate' ? '진동' : '벨소리'; }
  function ringerBehaviorText() {
    if (!ringer.respect) return '무음모드에서도 울림';
    if (ringer.ringerMode === 'silent') return '조용한 배너만';
    if (ringer.ringerMode === 'vibrate') return '진동 + 배너만';
    if (ringer.alertMode === 'silent') return '조용한 배너만';
    if (ringer.alertMode === 'vibrate') return '진동 + 배너만';
    return '정상 알림 + 목소리';
  }
  function ringerDetailText() {
    if (!ringer.respect) return '휴대폰이 무음·진동이어도 기상 알람처럼 소리와 목소리로 울려요';
    if (ringer.ringerMode === 'silent' || ringer.alertMode === 'silent') return '소리·진동·목소리 없이 알림 배너만 떠요';
    if (ringer.ringerMode === 'vibrate' || ringer.alertMode === 'vibrate') return '소리·목소리 없이 진동과 알림 배너만 울려요';
    return '알림음·진동·부모 목소리가 정상으로 울려요';
  }
  function ringerRowHtml() {
    if (!ringer.supported) return '';
    var rm = ringer.ringerMode === 'silent' ? 'silent' : ringer.ringerMode === 'vibrate' ? 'vibrate' : 'normal';
    var html = '<div class="hn-row hn-ringer" id="hnRingerRow" data-hn-ringer="' + (ringer.respect ? 'on' : 'off') + '">' +
      '<div class="hn-row-ico hn-ringer-ico" aria-hidden="true">' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="3.2" width="10" height="17.6" rx="2.4"/><path d="M10.6 17.6h2.8"/><path d="M5.2 10c-.6 1.2-.6 2.8 0 4"/><path d="M18.8 10c.6 1.2.6 2.8 0 4"/><path d="M3 8.4c-1.1 2.2-1.1 5 0 7.2"/><path d="M21 8.4c1.1 2.2 1.1 5 0 7.2"/></svg>' +
      '</div>' +
      '<div class="hn-row-main">' +
        '<b>휴대폰 무음/진동 모드 <span class="hn-nw">따르기</span> <span class="hn-def">(기본 켜짐)</span></b>' +
        '<small class="hn-ringer-now" id="hnRingerNow">지금 <span class="hn-mode-chip hn-mode-' + rm + '">' + ringerModeText(rm) + '</span> <b class="hn-behavior">' + ringerBehaviorText() + '</b> · ' + ringerDetailText() + '</small>' +
      '</div>' +
      '<button type="button" class="hn-switch" id="hnRingerSwitch" role="switch" aria-checked="' + (ringer.respect ? 'true' : 'false') + '" aria-label="휴대폰 무음/진동 모드 따르기" data-hn-act="ringer"' + (ringer.busy ? ' disabled' : '') + '></button>' +
    '</div>';
    if (ringer.err) html += '<div class="hn-ringer-err" role="alert">' + esc(ringer.err) + '</div>';
    return html;
  }
  function onRespectToggle() {
    if (!ringer.supported || ringer.busy || !plugin) return;
    var next = !ringer.respect;
    ringer.busy = true; ringer.err = '';
    renderIfOpen();
    var p = null;
    try { if (typeof plugin.setRespectRingerMode === 'function') p = plugin.setRespectRingerMode({ enabled: next }); } catch (e) { p = null; }
    if (!p || typeof p.then !== 'function') p = Promise.reject(new Error('setRespectRingerMode unavailable'));
    Promise.resolve(p).then(function (r) {
      ringer.busy = false;
      if (!applyRinger(r)) ringer.respect = next;
      ringer.err = '';
      renderIfOpen();
      toast(ringer.respect ? '휴대폰 무음/진동 모드를 따라요' : '무음모드에서도 울려요');
    }).catch(function () {
      ringer.busy = false;
      ringer.err = '무음/진동 설정을 바꾸지 못했어요. 잠시 뒤 다시 시도해 주세요.';
      renderIfOpen();
    });
  }

  function renderSheet() {
    if (!root) return;
    var body = root.querySelector('#hnBody');
    if (!body) return;
    var r = lastResult || {};
    var count = typeof r.scheduled === 'number' ? r.scheduled : 0;
    var nextTxt = fmtNext(r.nextAt);
    var nextTitle = r.nextTitle ? String(r.nextTitle).replace(/^[^\w가-힣]+/, '') : '';
    var hasRec = !!document.querySelector('.hn-voice');
    var recCount = Object.keys(recsMap()).length;
    var mir = readJSON(K_MIRROR, {});
    var mirCount = 0; var recs = recsMap();
    Object.keys(recs).forEach(function (k) { if (mir && mir[k] === recFingerprint(recs[k])) mirCount++; });
    var voiceHtml = recCount
      ? '<div class="hn-voice">🎙 부모 목소리 녹음 <b>' + recCount + '개</b> 중 <b>' + mirCount + '개</b>를 앱에 저장해 두었어요' + (mirCount < recCount ? ' (저장 중…)' : '') + '</div>'
      : '<div class="hn-voice">🎙 부모 목소리 녹음이 아직 없어요. 「잔소리」 탭에서 녹음하면 정시 알람 때 그 목소리로 읽어 줘요.</div>';

    var html = '' +
      '<div class="hn-row">' +
        '<div class="hn-row-ico">🔔</div>' +
        '<div class="hn-row-main"><b>알림 허용</b><small>알람 카드를 화면에 띄워요</small></div>' +
        badgeHtml(!!status.notifications) +
        (status.notifications ? '' : '<button class="btn btn-soft btn-sm hn-act" data-hn-act="notif">켜기</button>') +
      '</div>' +
      '<div class="hn-row">' +
        '<div class="hn-row-ico">⏱</div>' +
        '<div class="hn-row-main"><b>정확한 알람</b><small>정각에 딱 맞춰 울려요</small></div>' +
        badgeHtml(!!status.exactAlarm) +
        (status.exactAlarm ? '' : '<button class="btn btn-soft btn-sm hn-act" data-hn-act="exact">켜기</button>') +
      '</div>' +
      '<div class="hn-row">' +
        '<div class="hn-row-ico">🔋</div>' +
        '<div class="hn-row-main"><b>배터리 최적화 예외</b><small>앱이 잠들어도 알람이 멈추지 않아요</small></div>' +
        badgeHtml(!!status.batteryExempt) +
        (status.batteryExempt ? '' : '<button class="btn btn-soft btn-sm hn-act" data-hn-act="battery">켜기</button>') +
      '</div>' +
      ringerRowHtml() +
      '<div class="hn-sum">' +
        '<div class="hn-sum-top"><b>📅 예약된 앱 알람 ' + count + '개</b>' +
          (lastSyncAt ? '<span class="hn-sync-at">방금 맞춤</span>' : '') + '</div>' +
        '<div class="hn-next">' + (nextTxt ? ('다음 알람 · <b>' + esc(nextTxt) + ' ' + esc(nextTitle) + '</b>') : '앞으로 2일 안에 예약할 블록이 없어요') + '</div>' +
        '<div class="hn-note">' + (status.exactAlarm
          ? '화면이 잠겨 있거나 앱이 꺼져 있어도 정시에 알람과 부모 목소리가 울려요.'
          : '정확한 알람이 꺼져 있으면 몇 분 늦게 울릴 수 있어요. 「정확한 알람」을 켜 주세요.') + '</div>' +
      '</div>' +
      voiceHtml +
      '<button class="btn btn-primary btn-big btn-block hn-test" id="hnTestBtn"><svg class="hn-test-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.3c-3.3 0-5.3 2.45-5.3 5.65v3.35l-1.8 2.95c-.3.5.07 1.15.65 1.15h12.9c.58 0 .95-.65.65-1.15l-1.8-2.95V8.95c0-3.2-2-5.65-5.3-5.65z"/><path d="M9.75 19.35a2.45 2.45 0 0 0 4.5 0"/></svg><span>5초 뒤 테스트 알람</span></button>' +
      '<p class="hn-testmsg" id="hnTestMsg" aria-live="polite">' + esc(testMsg) + '</p>' +
      '<div class="hn-foot">' +
        '<button class="btn btn-ghost btn-sm" id="hnSyncBtn">🔄 알람 다시 맞추기</button>' +
        '<button class="btn btn-ghost btn-sm" id="hnCloseBtn">닫기</button>' +
      '</div>';
    body.innerHTML = html;

    body.querySelectorAll('[data-hn-act]').forEach(function (b) {
      b.addEventListener('click', function () { onPermAction(b.getAttribute('data-hn-act')); });
    });
    var tb = body.querySelector('#hnTestBtn');
    if (tb) tb.addEventListener('click', onTestAlarm);
    var sb = body.querySelector('#hnSyncBtn');
    if (sb) sb.addEventListener('click', function () { syncNow(true).then(function () { toast('앱 알람을 다시 맞췄어요'); }); });
    var cb = body.querySelector('#hnCloseBtn');
    if (cb) cb.addEventListener('click', closeSheet);
  }
  function renderIfOpen() { if (sheetOpen) renderSheet(); }

  function refreshStatus() {
    return plugin.getPermissionStatus().then(function (s) {
      permKnown = true;
      if (s) {
        status.notifications = !!s.notifications;
        status.exactAlarm = !!s.exactAlarm;
        status.batteryExempt = !!s.batteryExempt;
        status.sdkInt = s.sdkInt || 0;
        if (typeof s.respectRingerMode === 'boolean') applyRinger(s);
      }
      updateHeaderBadge();
      renderIfOpen();
      return status;
    }).catch(function () { return status; });
  }

  var permKnown = false;
  function updateHeaderBadge() {
    var btn = document.getElementById('hbNativeAlarmBtn');
    var qb = document.getElementById('alarmQuickBtn');
    var missing = !status.notifications || !status.exactAlarm || !status.batteryExempt;
    // v13.4: 권한이 하나라도 꺼지면 새 알람 퀵 제어 버튼(#alarmQuickBtn)에 작은 빨간 점 배지로만 깔끔히 표시한다.
    //        예전 헤더의 '📱 앱 알람' 글자 버튼은 이제 쓰지 않는다(항상 숨김 · 진입점은 ⋯ 정리·잔소리 탭·퀵 제어 시트).
    if (btn) {
      btn.hidden = true;
      btn.classList.toggle('hn-warn', missing);
      btn.setAttribute('aria-label', '앱 알람 설정');
    }
    var acOpen = !!document.querySelector('#modalRoot .ac-sheet');
    var showDot = !!(booted && permKnown && missing && !sheetOpen && !acOpen);
    if (qb) qb.classList.toggle('perm-warn', showDot);
    if (qb) qb.setAttribute('data-perm-warn', (booted && permKnown && missing) ? '1' : '0');
    try { document.body.classList.remove('hn-warn-on'); } catch (e) {}
  }
  /* v12: 앱 안 깔끔한 진입점 — ⋯ 정리 메뉴 1줄 + 잔소리 탭 작은 설정 링크 (네이티브에서만 노출) */
  function showEntries() {
    if (!booted) return;
    var els = document.querySelectorAll('[data-hn-entry]');
    for (var i = 0; i < els.length; i++) {
      var b = els[i];
      if (b.hidden) b.hidden = false;
      if (!b.__hnBound) {
        b.__hnBound = true;
        b.addEventListener('click', function (e) {
          e.preventDefault();
          // 메뉴 모달 안에서 눌렀으면 모달을 닫고 알람 설정 시트를 연다
          try { if (this.closest('#modalRoot')) { var mc = document.querySelector('#modalRoot [data-mclose]'); if (mc) mc.click(); } } catch (er) {}
          openSheet();
        });
      }
    }
  }

  function onPermAction(act) {
    if (act === 'ringer') { onRespectToggle(); return; }
    var p = null;
    if (act === 'notif') p = plugin.requestNotificationPermission();
    else if (act === 'exact') p = plugin.openExactAlarmSettings();
    else if (act === 'battery') p = plugin.openBatteryOptimizationSettings();
    if (!p || !p.then) return;
    p.then(function (s) {
      if (s) {
        if (typeof s.notifications === 'boolean') status.notifications = s.notifications;
        if (typeof s.exactAlarm === 'boolean') status.exactAlarm = s.exactAlarm;
        if (typeof s.batteryExempt === 'boolean') status.batteryExempt = s.batteryExempt;
      }
      updateHeaderBadge();
      renderIfOpen();
      if (act === 'exact' || act === 'battery') toast('설정 화면에서 켠 뒤 돌아오면 상태가 바뀌어요');
    }).catch(function () {});
  }

  function pickVoiceKey() {
    var recs = recsMap();
    var keys = Object.keys(recs);
    if (!keys.length) return '';
    // 시작 알람 녹음을 우선으로
    for (var i = 0; i < keys.length; i++) if (/\|start$/.test(keys[i])) return keys[i];
    return keys[0];
  }

  function onTestAlarm() {
    var vk = pickVoiceKey();
    var tLang = 'ko-KR', tRate = 1.0, tPitch = 1.0;
    try {
      var H = hb();
      if (H && typeof H.activeTone === 'function' && typeof H.voiceConfig === 'function') {
        var at = H.activeTone();
        if (at && at.id) {
          var vc = H.voiceConfig(at.id);
          if (vc) {
            if (vc.lang) tLang = vc.lang;
            if (typeof vc.rate === 'number' && isFinite(vc.rate)) tRate = vc.rate;
            if (typeof vc.pitch === 'number' && isFinite(vc.pitch)) tPitch = vc.pitch;
          }
        }
      }
    } catch (e) {}
    var payload = {
      title: '⏰ 잔소리 스케줄러 테스트 알람',
      body: vk ? '부모 목소리 녹음으로 테스트 알람을 울렸어요!' : '알림 소리와 진동으로 테스트 알람을 울렸어요!',
      voiceKey: vk,
      lang: tLang,
      rate: tRate,
      pitch: tPitch
    };
    plugin.testAlarmNow(payload).then(function () {
      testMsg = vk
        ? '5초 뒤 알람이 울려요! 홈 버튼을 눌러 화면을 잠가 보세요. (부모 목소리 녹음 재생)'
        : '5초 뒤 알람이 울려요! 홈 버튼을 눌러 화면을 잠가 보세요.';
      renderSheet();
      clearTimeout(testMsgTimer);
      testMsgTimer = setTimeout(function () { testMsg = ''; renderIfOpen(); }, 12000);
    }).catch(function () {
      testMsg = '테스트 알람을 걸지 못했어요. 잠시 뒤 다시 시도해 주세요.';
      renderSheet();
    });
  }

  function openSheet() {
    if (!root) return;
    sheetOpen = true;
    testMsg = '';
    root.hidden = false;
    document.documentElement.style.overflow = 'hidden';
    updateHeaderBadge();
    refreshStatus();
    refreshRinger();
    syncNow(true);
    renderSheet();
    var closeBtn = root.querySelector('#hnCloseBtn');
    if (closeBtn) { try { closeBtn.focus(); } catch (e) {} }
  }
  function closeSheet() {
    sheetOpen = false;
    if (root) root.hidden = true;
    document.documentElement.style.overflow = '';
    updateHeaderBadge();
    refreshStatus();
  }

  var toastTimer = 0;
  function toast(msg) {
    var el = document.getElementById('hnToast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'hnToast';
      el.className = 'hn-toast';
      el.setAttribute('role', 'status');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 2600);
  }

  function buildDom() {
    injectCss();
    root = document.createElement('div');
    root.id = 'hbNativeRoot';
    root.className = 'hn-root';
    root.hidden = true;
    root.innerHTML = '<div class="hn-backdrop" data-hn-close></div>' +
      '<div class="hn-sheet" role="dialog" aria-modal="true" aria-labelledby="hnTitle">' +
        '<div class="sheet-grip"></div>' +
        '<h2 class="sheet-title" id="hnTitle">📱 앱 알람 설정</h2>' +
        '<p class="hn-sub">앱을 꺼 두거나 화면이 잠겨 있어도 정시에 알람과 부모 목소리가 울려요. 아래 3가지를 모두 켜 주세요.</p>' +
        '<div id="hnBody"></div>' +
      '</div>';
    document.body.appendChild(root);
    root.addEventListener('click', function (e) {
      if (e.target && e.target.closest && e.target.closest('[data-hn-close]')) closeSheet();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && sheetOpen) closeSheet();
    });
  }

  function bindHeaderButton() {
    var btn = document.getElementById('hbNativeAlarmBtn');
    if (!btn) {
      try {
        var chip = document.getElementById('dateChip');
        if (chip && chip.parentNode) {
          btn = document.createElement('button');
          btn.id = 'hbNativeAlarmBtn';
          btn.type = 'button';
          btn.className = 'hn-head-btn';
          btn.setAttribute('aria-label', '앱 알람 설정');
          btn.textContent = '📱 앱 알람';
          chip.parentNode.insertBefore(btn, chip);
        }
      } catch (e) { btn = null; }
    }
    if (!btn) return;
    if (!btn.__hnBound) { btn.__hnBound = true; btn.addEventListener('click', openSheet); }
    updateHeaderBadge();
  }

  /* ───────────── 시작 · 주기 점검 ───────────── */
  var booted = false;
  function boot() {
    if (booted) return; booted = true;
    buildDom();
    bindHeaderButton();
    refreshStatus();
    refreshRinger();
    syncVoices();
    syncNow(true);
    showEntries();
    updateHeaderBadge();
    setInterval(function () {
      // 일정·설정·녹음이 바뀌면 자동으로 다시 맞춘다
      var items = buildSchedule();
      if (scheduleSignature(items) !== lastSig) syncNow(false);
      syncVoices();
      showEntries();
      updateHeaderBadge();
      if (sheetOpen) refreshRinger();
    }, 2500);
    setInterval(function () { showEntries(); updateHeaderBadge(); }, 700);
    setInterval(function () { syncNow(true); }, 15 * 60 * 1000);
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') { refreshStatus(); refreshRinger(); syncVoices(); syncNow(true); showEntries(); updateHeaderBadge(); }
    });
    window.addEventListener('focus', function () { refreshStatus(); refreshRinger(); updateHeaderBadge(); });
    try { var tb = document.getElementById('tabbarInner'); if (tb) tb.addEventListener('click', function () { setTimeout(updateHeaderBadge, 30); }, true); } catch (e) {}
    // 탭 전환·모달 열기처럼 화면이 다시 그려지는 클릭 직후 진입점과 헤더 배지를 바로 맞춘다
    document.addEventListener('click', function () { setTimeout(function () { showEntries(); updateHeaderBadge(); }, 50); }, true);
  }

  var waitingReady = false;
  function whenReady() {
    if (waitingReady || booted) return; waitingReady = true;
    var tries = 0;
    (function check() {
      if (booted) return;
      if (window.HB && window.__hbReady) return boot();
      if (tries++ > 200) return boot();
      setTimeout(check, 100);
    })();
  }

  function exposeApi() {
    if (window.HaruNativeAlarm) return;
    // 시험·디버그용 (앱 내부에서만 — 네이티브로 감지된 뒤에만 노출)
    window.HaruNativeAlarm = {
      available: true,
      plugin: plugin,
      buildSchedule: buildSchedule,
      syncNow: syncNow,
      syncVoices: syncVoices,
      refreshStatus: refreshStatus,
      refreshRinger: refreshRinger,
      getRinger: function () { return ringer; },
      openSheet: openSheet,
      closeSheet: closeSheet,
      getStatus: function () { return status; },
      getLastResult: function () { return lastResult; }
    };
  }

  // v13.4: app.js 가 알람·스케줄 상태를 바꾸면 즉시 예약 알람을 다시 맞춘다(cancelAll 또는 재예약)
  try {
    window.addEventListener('hb-alarm-control', function () {
      if (!plugin) return;
      lastSig = '';
      syncNow(true);
      renderIfOpen();
      updateHeaderBadge();
    });
  } catch (eACL) {}

  var watchTimer = 0, watchTries = 0;
  function tryBoot() {
    if (booted) return true;
    var pl = findNativePlugin();
    if (!pl) return false;
    plugin = pl;
    exposeApi();
    whenReady();
    return true;
  }
  function startWatch() {
    if (tryBoot()) return;
    // Capacitor 브리지가 늦게 주입되는 원격 URL(server.url) 환경 대비: DOMContentLoaded · load · 가시화 + 250ms×20(최대 5초)
    watchTimer = setInterval(function () {
      if (booted) { clearInterval(watchTimer); watchTimer = 0; return; }
      watchTries++;
      if (findNativePlugin()) { clearInterval(watchTimer); watchTimer = 0; tryBoot(); return; }
      if (watchTries >= 20) { clearInterval(watchTimer); watchTimer = 0; }
    }, 250);
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tryBoot);
    window.addEventListener('load', tryBoot);
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') tryBoot(); });
  }
  startWatch();
})();
