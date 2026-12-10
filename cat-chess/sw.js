/* 고양이 체스 — service worker (cache-first, network fallback)
   범위: /happystudy/cat-chess/ */
const BASE = '/happystudy/cat-chess/';
const CACHE = 'cat-chess-v7';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'pieces/king.webp',
  BASE + 'pieces/queen.webp',
  BASE + 'pieces/rook.webp',
  BASE + 'pieces/bishop.webp',
  BASE + 'pieces/knight.webp',
  BASE + 'pieces/pawn.webp',
];

async function precache() {
  const cache = await caches.open(CACHE);
  await Promise.all(
    PRECACHE.map((url) => cache.add(new Request(url, { cache: 'reload' })).catch(() => null))
  );
}

self.addEventListener('install', (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k !== CACHE && k.indexOf('cat-chess') === 0)
      .map((k) => caches.delete(k)));
    await precache();   // 설치 때 못 받은 파일이 있으면 여기서 한 번 더
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 페이지 이동: 캐시된 index.html 우선, 없으면 네트워크
  if (req.mode === 'navigate') {
    event.respondWith(
      caches.match(BASE + 'index.html').then((hit) => hit || fetch(req).catch(() => caches.match(BASE)))
    );
    return;
  }

  event.respondWith(
    caches.match(req, { ignoreSearch: false }).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && res.ok && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      });
    })
  );
});
