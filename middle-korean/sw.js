/* 중학 국어 · 언어영역 — service worker (v29)
   범위: /happystudy/middle-korean/
   · 페이지(index.html)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · 아이콘·매니페스트 등 정적 파일은 캐시 우선 + 뒤에서 갱신.
   · 필수 문서(index.html)가 새 캐시에 확실히 저장된 뒤에만 예전 캐시를 지웁니다.
     저장하지 못했으면 예전 캐시를 남기고, 탐색 실패 때 현재/이전 캐시의
     index.html 또는 루트(BASE) HTML로 엽니다 (R28-04). */
const BASE = '/happystudy/middle-korean/';
const CORE = BASE + 'index.html';
const CACHE = 'middle-korean-v29';
const PRECACHE = [
  BASE,
  CORE,
  BASE + 'manifest.webmanifest',
  BASE + 'munji-library.webp',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
];

function isMkCache(k){ return k.indexOf('middle-korean') === 0; }

async function cacheCoreOk(name){
  try {
    const cache = await caches.open(name);
    const hit = await cache.match(CORE);
    return !!(hit && hit.ok);
  } catch (e) { return false; }
}

/* 받지 못한 파일은 건너뛰고, 필수 문서(index.html) 저장 여부를 돌려준다 */
async function precache(){
  const cache = await caches.open(CACHE);
  await Promise.all(PRECACHE.map(async (url) => {
    try {
      const res = await fetch(new Request(url, { cache: 'reload' }));
      if (!res || !res.ok) return;
      await cache.put(url, res.clone());
    } catch (e) {}
  }));
  return cacheCoreOk(CACHE);
}

/* 필수 문서가 새 캐시에 저장된 것이 확인될 때에만 예전 캐시를 지운다 */
async function cleanupOldCaches(){
  if (!(await cacheCoreOk(CACHE))) return false;
  try {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k !== CACHE && isMkCache(k))
      .map((k) => caches.delete(k)));
  } catch (e) {}
  return true;
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    await precache();
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    await precache();
    await cleanupOldCaches();
    await self.clients.claim();
  })());
});

/* 탐색 실패 시 대체 문서: 새 캐시 → 예전 캐시 순서로 index.html, 없으면 루트(BASE) HTML */
async function findDocumentFallback(){
  try {
    const keys = await caches.keys();
    const ordered = [CACHE].concat(keys.filter((k) => k !== CACHE && isMkCache(k)));
    for (let i = 0; i < ordered.length; i++) {
      const cache = await caches.open(ordered[i]);
      const urls = [CORE, BASE];
      for (let j = 0; j < urls.length; j++) {
        const hit = await cache.match(urls[j]);
        if (hit && hit.ok) return hit;
      }
    }
  } catch (e) {}
  return null;
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 페이지 이동: 네트워크 우선(2.5초), 실패하거나 오류 응답이면 캐시 문서로
  if (req.mode === 'navigate') {
    event.respondWith(new Promise((resolve) => {
      let settled = false;
      const finish = (res) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(res);
      };
      const fallback = () => {
        findDocumentFallback().then((hit) => finish(hit || Response.error()))
          .catch(() => finish(Response.error()));
      };
      const timer = setTimeout(fallback, 2500);
      fetch(req).then(async (res) => {
        if (res && res.ok) {
          try {
            const c = await caches.open(CACHE);
            await c.put(CORE, res.clone());
            await cleanupOldCaches();
          } catch (e) {}
          finish(res);
        } else {
          const hit = await findDocumentFallback();
          finish(hit || res);
        }
      }).catch(() => { fallback(); });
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
