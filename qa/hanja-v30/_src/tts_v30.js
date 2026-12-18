const TTS = {
  zh: null, warned: false,
  /* v30 — 1순위 엔진: Web Audio(디코딩한 AudioBuffer를 BufferSource로 [s, s+d]만 정확히 재생) */
  ctx: null, srcs: [], bufs: {}, bufP: {}, ab: {}, abP: {}, lru: [], BUFS_MAX: 6,
  /* v29 폴백 엔진: HTMLAudioElement(AudioContext가 없거나 decodeAudioData가 실패할 때만) */
  audio: null, els: {}, token: 0, timer: null, curBtn: null, pending: null,
  pick(){
    if (!('speechSynthesis' in window)) return;
    let v = [];
    try { v = speechSynthesis.getVoices() || []; } catch (e) { v = []; }
    this.zh = v.find((x) => /^zh/i.test(x.lang)) || null;
  },
  /* 오프라인 스프라이트에 이 텍스트의 구간이 있는가 */
  has(text){ const e = ZH_IDX[text]; return !!(e && e.length >= 3 && e[2] > 0); },
  canZh(text){ return this.has(text) || ('speechSynthesis' in window); },
  _url(fi){
    const fs = ZH_META.files || [];
    return fs[fi] || fs[0] || 'assets/zh-chunk-01.mp3';
  },
  /* ── Web Audio 엔진 ─────────────────────────────────────────────
     · unlock(): 클릭 핸들러와 같은 동기 시점에 AudioContext 생성 + resume() → 모바일 자동재생 잠금 해제.
       이후 디코딩이 끝난 콜백에서 BufferSource.start()를 해도 안드로이드 WebView에서 차단되지 않는다.
     · 스프라이트는 24개 작은 조각(assets/zh-chunk-01..24.mp3, 각 ≈0.4MB)이다. 조각 하나만 받아
       decodeAudioData로 풀어 AudioBuffer LRU(6개)에 둔다 → 한 조각 ≈18MB, 전체를 풀지 않는다.
     · 클립 사이 순수 무음 180ms가 들어 있어 start(0, s, d)로 구간을 정확히 잘라도 다음 글자가 섞이지 않는다. */
  unlock(){
    try {
      if (this.ctx){
        if (this.ctx.state === 'suspended' && this.ctx.resume){ try { const pr = this.ctx.resume(); if (pr && pr.catch) pr.catch(() => {}); } catch (e) {} }
        return this.ctx;
      }
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      let c = null;
      try { c = new AC(ZH_META && ZH_META.sr ? { sampleRate: ZH_META.sr } : undefined); } catch (e) { c = new AC(); }
      this.ctx = c;
      if (c.state === 'suspended' && c.resume){ try { const pr = c.resume(); if (pr && pr.catch) pr.catch(() => {}); } catch (e) {} }
      return c;
    } catch (e) { this.ctx = null; return null; }
  },
  _fetchAb(fi){
    if (this.ab[fi]) return Promise.resolve(this.ab[fi]);
    if (this.abP[fi]) return this.abP[fi];
    const url = this._url(fi);
    const p = fetch(url, { cache: 'force-cache' })
      .then((r) => { if (!r || !r.ok) throw new Error('http ' + (r && r.status)); return r.arrayBuffer(); })
      .then((ab) => { this.ab[fi] = ab; return ab; })
      .catch((err) => { if (this.abP[fi] === p) this.abP[fi] = null; throw err; });
    this.abP[fi] = p;
    return p;
  },
  _touch(fi){ const i = this.lru.indexOf(fi); if (i !== -1) this.lru.splice(i, 1); this.lru.push(fi); },
  _put(fi, b){
    this.bufs[fi] = b; this._touch(fi);
    while (this.lru.length > this.BUFS_MAX){
      const old = this.lru[0];
      if (old === fi){ this._touch(fi); break; }
      this.lru.shift();
      delete this.bufs[old]; this.bufP[old] = null;
    }
  },
  _decode(fi){
    if (this.bufs[fi]){ this._touch(fi); return Promise.resolve(this.bufs[fi]); }
    if (this.bufP[fi]) return this.bufP[fi];
    const c = this.unlock();
    if (!c) return Promise.reject(new Error('no audio context'));
    const p = this._fetchAb(fi).then((ab) => new Promise((res, rej) => {
      let done = false;
      const ok = (b) => { if (done) return; done = true; if (!b) { rej(new Error('empty buffer')); return; } this._put(fi, b); res(b); };
      const bad = (e) => { if (done) return; done = true; rej(e || new Error('decode failed')); };
      try {
        /* decodeAudioData는 넘긴 ArrayBuffer를 detach하므로 캐시본의 복사본을 넘긴다 */
        const ret = c.decodeAudioData(ab.slice(0), ok, bad);
        if (ret && ret.then) ret.then(ok, bad);
      } catch (e) { bad(e); }
    }));
    this.bufP[fi] = p;
    p.catch(() => { if (this.bufP[fi] === p) this.bufP[fi] = null; });
    return p;
  },
  warm(){
    try {
      const n = Math.max(1, (ZH_META.files || []).length);
      for (let i = 0; i < n; i++) this._fetchAb(i).catch(() => {});
    } catch (e) {}
  },
  _stopSrcs(){
    const ss = this.srcs || []; this.srcs = [];
    ss.forEach((s) => { try { s.onended = null; } catch (e) {} try { s.stop(); } catch (e) {} try { s.disconnect(); } catch (e) {} });
  },
  /* ── HTMLAudioElement 폴백 (v29 방식 보완) ───────────────────── */
  load(fi){
    fi = fi | 0;
    if (this.els[fi]) return this.els[fi].a;
    const a = new Audio();
    a.preload = 'auto';
    try { a.setAttribute('playsinline', ''); } catch (e) {}
    const rec = this.els[fi] = { a: a, promise: null };
    if (!this.audio) this.audio = a;
    a.addEventListener('loadedmetadata', () => this._kick());
    a.addEventListener('canplay', () => this._kick());
    const url = this._url(fi);
    const setSrc = (src) => { try { a.src = src; a.load(); } catch (e) {} };
    rec.promise = fetch(url, { cache: 'force-cache' })
      .then((r) => { if (!r || !r.ok) throw new Error('http ' + (r && r.status)); return r.blob(); })
      .then((bm) => { try { setSrc(URL.createObjectURL(bm)); } catch (e) { setSrc(url); } })
      .catch(() => { setSrc(url); });
    return a;
  },
  _kick(){
    if (!this.pending) return;
    if (this.pending.tok !== this.token) { this.pending = null; return; }
    const p = this.pending; this.pending = null;
    p.begin();
  },
  stop(){
    this.token++;
    if (this.timer){ clearTimeout(this.timer); this.timer = null; }
    this.pending = null;
    this._stopSrcs();
    Object.keys(this.els).forEach((k) => { try { this.els[k].a.pause(); } catch (e) {} });
    if (this.curBtn){ try { this.curBtn.classList.remove('speaking'); } catch (e) {} }
    this.curBtn = null;
  },
  _toastPlayFail(){
    const now = Date.now();
    if (this._failToastT && now - this._failToastT < 2400) return;
    this._failToastT = now;
    try { toast('발음을 재생하지 못했어요 — 다시 눌러 주세요.'); } catch (e) {}
  },
  /* [조각번호, 조각 안 시작ms, 길이ms] 구간들 — 여러 개면 이어서 재생(시 낭송) */
  playClip(entries, btn){
    const list = (entries || []).filter((e) => e && e.length >= 3 && e[2] > 0);
    if (!list.length) return;
    const my = ++this.token;
    if (this.timer){ clearTimeout(this.timer); this.timer = null; }
    this.pending = null;
    this._stopSrcs();
    if (this.curBtn && this.curBtn !== btn){ try { this.curBtn.classList.remove('speaking'); } catch (e) {} }
    this.curBtn = btn || null;
    if (btn){ try { btn.classList.add('speaking'); } catch (e) {} }
    const finish = () => {
      if (my !== this.token) return;
      if (this.timer){ clearTimeout(this.timer); this.timer = null; }
      if (btn){ try { btn.classList.remove('speaking'); } catch (e) {} }
      if (this.curBtn === btn) this.curBtn = null;
    };
    /* 같은 클릭 핸들러 안(동기)에서 AudioContext를 깨운다 */
    const c = this.unlock();
    if (c){ this._playWeb(list, 0, my, btn, finish, c); return; }
    /* AudioContext가 아예 없을 때: 클릭 시점(동기)에 <audio>를 한 번 재생해 잠금 해제 */
    try {
      const el0 = this.load(list[0][0] | 0);
      const pr0 = el0.play();
      if (pr0 && pr0.catch) pr0.catch(() => {});
      setTimeout(() => { try { el0.pause(); } catch (e) {} }, 30);
    } catch (e) {}
    this._playEl(list, 0, my, btn, finish);
  },
  _playWeb(list, i, my, btn, finish, c){
    if (my !== this.token) return;
    if (i >= list.length){ finish(); return; }
    const fi = list[i][0] | 0;
    const s = Math.max(0, (list[i][1] || 0) / 1000);
    const d = Math.max(0.05, (list[i][2] || 0) / 1000);
    this._decode(fi).then((buf) => {
      if (my !== this.token) return;
      try {
        if (c.state === 'suspended' && c.resume){ try { const pr = c.resume(); if (pr && pr.catch) pr.catch(() => {}); } catch (e) {} }
        const src = c.createBufferSource();
        src.buffer = buf;
        src.connect(c.destination);
        let done = false;
        src.onended = () => {
          if (done) return; done = true;
          const k = this.srcs.indexOf(src); if (k !== -1) this.srcs.splice(k, 1);
          if (my !== this.token) return;
          if (i + 1 < list.length) this._playWeb(list, i + 1, my, btn, finish, c);
          else finish();
        };
        this.srcs.push(src);
        const off = Math.min(s, Math.max(0, buf.duration - 0.02));
        const dur = Math.min(d, Math.max(0.05, buf.duration - off));
        /* v30: setTimeout 감시 없이 BufferSource가 [s, s+d]만 정확히 재생하고 끝나면 onended */
        src.start(0, off, dur);
      } catch (e) {
        this._playEl(list, i, my, btn, finish);
      }
    }).catch(() => {
      if (my !== this.token) return;
      /* 디코딩 실패 → HTMLAudioElement 폴백 */
      this._playEl(list, i, my, btn, finish);
    });
  },
  _playEl(list, i, my, btn, finish){
    if (my !== this.token) return;
    if (i >= list.length){ finish(); return; }
    const fi = list[i][0] | 0;
    const s = (list[i][1] || 0) / 1000;
    const d = Math.max(0.05, (list[i][2] || 0) / 1000);
    const end = s + d;
    const el = this.load(fi);
    this.audio = el;
    Object.keys(this.els).forEach((k) => { const o = this.els[k].a; if (o !== el){ try { o.pause(); } catch (e) {} } });
    const begin = () => {
      if (my !== this.token) return;
      let seeked = false;
      try { el.addEventListener('seeked', () => { seeked = true; }, { once: true }); } catch (e) {}
      try { el.currentTime = s; } catch (e) {}
      let pr = null;
      try { pr = el.play(); } catch (e) {}
      if (pr && pr.catch) pr.catch(() => {
        /* v30: play() 거부를 조용히 삼키지 않는다 */
        if (my === this.token) this._toastPlayFail();
        finish();
      });
      const t0 = (window.performance && performance.now) ? performance.now() : Date.now();
      const poll = () => {
        if (my !== this.token) return;
        const now = (window.performance && performance.now) ? performance.now() : Date.now();
        if (el.seeking){ this.timer = setTimeout(poll, 15); return; }
        if (el.paused || el.ended){
          if (now - t0 > 260){ finish(); return; }
        } else if ((seeked || now - t0 > 90) && el.currentTime >= end - 0.004){
          /* v30: seek가 끝난 뒤에만 끝 지점을 판정한다(이전엔 오래된 currentTime으로 즉시 정지) */
          try { el.pause(); } catch (e) {}
          if (i + 1 < list.length) this._playEl(list, i + 1, my, btn, finish); else finish();
          return;
        }
        this.timer = setTimeout(poll, 10);
      };
      this.timer = setTimeout(poll, 15);
    };
    if (el.readyState >= 1 && !el.seeking) begin();
    else {
      try { el.currentTime = s; } catch (e) {}
      this.pending = { tok: my, begin: begin };
    }
  },
  speak(text, btn, py){
    if (!text) return;
    /* 1) 오프라인 스프라이트 — 기기에 중국어 음성이 없어도 100% 재생된다 */
    if (this.has(text)){ this.playClip([ZH_IDX[text]], btn); return; }
    /* 2) 스프라이트에 없는 문장은 기기 음성으로 */
    const label = py || (btn && btn.dataset.py) || '';
    if (!('speechSynthesis' in window)) {
      toast('이 기기에서는 중국어 발음을 재생할 수 없어요. 병음 ' + (label ? '(' + label + ')' : '') + '을 보고 따라 읽어 보세요.');
      return;
    }
    this.stop();
    this.pick();
    try { speechSynthesis.cancel(); } catch (e) {}
    const u = new SpeechSynthesisUtterance(text);
    u.lang = 'zh-CN';
    u.rate = 0.85;
    if (this.zh) u.voice = this.zh;
    const stop = () => { if (btn) btn.classList.remove('speaking'); };
    u.onstart = () => { if (btn) btn.classList.add('speaking'); };
    u.onend = stop;
    u.onerror = stop;
    setTimeout(stop, 4500);
    try { speechSynthesis.speak(u); } catch (e) { stop(); }
    if (!this.zh && !this.warned) {
      this.warned = true;
      toast('이 기기에는 중국어 음성(zh-CN)이 없어요 — 병음을 함께 봐 주세요.');
    }
  },
  /* 시 한 수 낭송 — 줄마다 스프라이트 구간을 이어서 재생(없는 줄이 있으면 기기 음성) */
  speakLines(lines, btn, py){
    const arr = (lines || []).filter((t) => t);
    if (!arr.length) return;
    if (arr.every((t) => this.has(t))){ this.playClip(arr.map((t) => ZH_IDX[t]), btn); return; }
    if (!('speechSynthesis' in window)) {
      toast('이 기기에서는 중국어 낭송을 재생할 수 없어요. 병음' + (py ? ' (' + py + ')' : '') + '을 보고 따라 읽어 보세요.');
      return;
    }
    this.stop();
    this.pick();
    try { speechSynthesis.cancel(); } catch (e) {}
    const stop = () => { if (btn) btn.classList.remove('speaking'); };
    arr.forEach((text, i) => {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = 'zh-CN';
      u.rate = 0.8;
      if (this.zh) u.voice = this.zh;
      if (i === 0) u.onstart = () => { if (btn) btn.classList.add('speaking'); };
      if (i === arr.length - 1) { u.onend = stop; u.onerror = stop; }
      try { speechSynthesis.speak(u); } catch (e) { stop(); }
    });
    setTimeout(stop, 6000 + arr.length * 1400);
    if (!this.zh && !this.warned) {
      this.warned = true;
      toast('이 기기에는 중국어 음성(zh-CN)이 없어요 — 병음을 함께 봐 주세요.');
    }
  }
};
