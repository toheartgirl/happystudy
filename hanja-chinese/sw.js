/* 한자 · 사자성어 · 중국어 — service worker
   범위: /happystudy/hanja-chinese/
   · 페이지(index.html)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · 아이콘·매니페스트 등 정적 파일은 캐시 우선 + 뒤에서 갱신.

   2026-12-18 v25 (필순 안내 — 한국 정자·중국 표준 둘 다)
   · 캐시 이름만 v25로 올렸다(내용 변경 없음). index.html v25와 짝을 맞춘다.

   2026-12-17 v24 (P1-OFFLINE 수정)
   · install: 필수 파일을 하나라도 저장하지 못하면(catch로 삼키지 않고) install을 실패시킨다.
     그러면 브라우저가 새 워커를 버리고 기존 정상 워커·캐시를 그대로 둔다.
   · activate: 새 캐시에 필수 파일이 전부 들어 있는지 확인한 뒤에만 구버전 캐시를 지운다.
   · install에서 이미 받은 파일을 activate에서 다시 받지 않는다(중복 다운로드 제거).
   · 캐시 목록에서 디렉터리 주소(BASE)를 뺐다. index.html과 같은 파일을 두 번 받던 중복이다.
*/
const BASE = '/happystudy/hanja-chinese/';
const CACHE = 'hanja-chinese-v25';
const PRECACHE = [
  // index.html을 가장 먼저 — 저장 공간이 모자라 실패하더라도 오프라인 페이지부터 확보한다
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  // 2026-12-14: 홈 '한자 아지트' 3D 장면·카드 아이콘·폰트도 오프라인에 남긴다
  BASE + 'assets/scene-cat-c.webp',
  BASE + 'assets/icon-books.webp',
  BASE + 'assets/icon-pad.webp',
  BASE + 'assets/icon-scroll.webp',
  BASE + 'assets/icon-racer.webp',
  // HS-25: CSS가 요청하는 .woff와 사전 저장 경로를 맞춘다(오프라인에서 글꼴 누락)
  BASE + 'fonts/jua-400.woff',
  BASE + 'fonts/black-han-sans.woff',
  // 2026-12-15(v18): 1,800자·어문회 배정 범위·약자·HSK 3.0 1,000단어·모의고사 데이터도 오프라인에 남긴다
  BASE + 'data-hanja.js',
  BASE + 'data-official.js',
  BASE + 'data-yakja.js',
  BASE + 'data-hsk.js',
  BASE + 'data-exam.js',
  BASE + 'data-rest.js',
  // 2026-12-17(v21): 오프라인 필순(획순) 애니메이션 데이터 + 라이선스 원문
  BASE + 'data-strokes.js',
  BASE + 'ARPHICPL.TXT',
  BASE + 'ARPHICPL.js',
];

const shortName = (url) => String(url).replace(BASE, '');

/* 캐시에 없는 필수 파일 목록 */
async function missingFiles() {
  let cache;
  try {
    cache = await caches.open(CACHE);
  } catch (e) {
    return PRECACHE.slice();
  }
  const missing = [];
  for (const url of PRECACHE) {
    let hit = null;
    try { hit = await cache.match(url); } catch (e) { hit = null; }
    if (!hit) missing.push(url);
  }
  return missing;
}

/* 필수 파일 저장 — 하나라도 실패하면 예외를 던진다(성공으로 넘기지 않는다) */
async function precache() {
  let existed = false;
  try { existed = await caches.has(CACHE); } catch (e) { existed = false; }
  const cache = await caches.open(CACHE);
  const failed = [];
  let lastErr = null;
  for (const url of PRECACHE) {
    try {
      await cache.add(new Request(url, { cache: 'reload' }));
    } catch (e) {
      failed.push(shortName(url));
      lastErr = e;
    }
  }
  if (failed.length) {
    // 이번 install에서 새로 만든 반쪽 캐시는 남기지 않는다.
    // (이미 있던 캐시 = 구버전이 쓰던 정상 캐시는 건드리지 않는다)
    if (!existed) {
      try { await caches.delete(CACHE); } catch (e) {}
    }
    const err = new Error('필수 파일 저장 실패 ' + failed.length + '/' + PRECACHE.length
      + ': ' + failed.join(', ') + (lastErr && lastErr.name ? ' (' + lastErr.name + ')' : ''));
    err.failed = failed;
    err.cacheDeleted = !existed;
    throw err;
  }
  return PRECACHE.length;
}

/* 앱 화면에 '오프라인 저장 실패'를 알린다 — 조용히 넘어가면 아이는 오프라인에서 빈 화면을 만난다 */
async function notifyClients(payload) {
  try {
    const list = await self.clients.matchAll({ includeUncontrolled: true, type: 'window' });
    for (const c of list) {
      try { c.postMessage(payload); } catch (e) {}
    }
  } catch (e) {}
  try { console.warn('[hanja-sw]', payload.type, payload.message || '', payload.failed || ''); } catch (e) {}
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    try {
      await precache();
    } catch (e) {
      // install을 실패시킨다 → 새 워커는 버려지고, 지금 쓰던 정상 워커와 캐시가 그대로 남는다
      await notifyClients({
        type: 'HJ_SW_PRECACHE_FAIL',
        stage: 'install',
        failed: e.failed || [],
        message: String(e.message || e)
      });
      throw e;
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // 새 캐시가 필수 파일을 모두 갖췄을 때만 구버전 캐시를 지운다
    let missing = await missingFiles();
    if (missing.length) {
      try { await precache(); } catch (e) {}
      missing = await missingFiles();
    }
    if (missing.length) {
      await notifyClients({
        type: 'HJ_SW_PRECACHE_FAIL',
        stage: 'activate',
        failed: missing.map(shortName),
        message: '새 캐시가 불완전해 구버전 캐시를 지우지 않았습니다: ' + missing.map(shortName).join(', ')
      });
      // 활성화를 실패시켜 구버전 워커·캐시를 그대로 둔다
      throw new Error('activate 중단 — 새 캐시 불완전(' + missing.map(shortName).join(', ') + ')');
    }
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k !== CACHE && k.indexOf('hanja-chinese') === 0)
      .map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 페이지 이동: 네트워크 우선(2.5초), 실패하면 캐시
  if (req.mode === 'navigate') {
    event.respondWith(new Promise((resolve) => {
      let settled = false;
      const fallback = () => {
        if (settled) return;
        settled = true;
        caches.match(BASE + 'index.html').then((hit) => resolve(hit || Response.error()));
      };
      const timer = setTimeout(fallback, 2500);
      fetch(req).then((res) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(BASE + 'index.html', copy)).catch(() => {});
        }
        resolve(res);
      }).catch(() => {
        clearTimeout(timer);
        fallback();
      });
    }));
    return;
  }

  // 정적 파일: 캐시 우선 + 뒤에서 갱신
  event.respondWith(
    caches.match(req).then((hit) => {
      const network = fetch(req).then((res) => {
        if (res && res.ok && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      });
      if (hit) { network.catch(() => {}); return hit; }
      return network;
    })
  );
});
