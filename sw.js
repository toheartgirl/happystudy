/* 해피스터디 (HappyStudy) — 허브 서비스워커
   · 예전 루트 '고양이 체스' 서비스워커의 캐시(cat-chess-v1~v6)와 이전 허브 캐시(hub-v*)를 정리합니다.
   · 허브 페이지(/)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다. */
const BASE = '/happystudy/';
const CACHE = 'hub-v20';
const PRECACHE = [BASE, BASE + 'index.html'];

const LEGACY = /^cat-chess-v[1-6]$/;
const HUB_VER = /^hub-v\d+$/;

async function precache() {
  const cache = await caches.open(CACHE);
  await Promise.all(
    PRECACHE.map((url) => cache.add(new Request(url, { cache: 'reload' })).catch(() => null))
  );
  return !!(await cache.match(BASE + 'index.html'));
}

self.addEventListener('install', (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // 새 허브 캐시를 먼저 채운 뒤에만 옛 캐시를 지운다(업데이트 중 오프라인으로 캐시가 비는 일 방지)
    const ready = await precache();
    if (ready) {
      const keys = await caches.keys();
      await Promise.all(keys
        .filter((k) => LEGACY.test(k) || (HUB_VER.test(k) && k !== CACHE))
        .map((k) => caches.delete(k)));
    }
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  const isHubPage = url.pathname === BASE || url.pathname === BASE + 'index.html';
  if (!isHubPage) return;

  // 허브 페이지: 네트워크 우선(2.5초), 실패하면 캐시
  event.respondWith(new Promise((resolve) => {
    let settled = false;
    const fallback = () => {
      if (settled) return;
      settled = true;
      caches.open(CACHE)
        .then((c) => c.match(BASE + 'index.html'))
        .then((hit) => hit || caches.match(BASE + 'index.html'))
        .then((hit) => resolve(hit || Response.error()))
        .catch(() => resolve(Response.error()));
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
});
