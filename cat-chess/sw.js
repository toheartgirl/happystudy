/* 고양이 체스 — service worker (cache-first, network fallback)
   범위: /happystudy/cat-chess/ */
const BASE = '/happystudy/cat-chess/';
const CACHE = 'cat-chess-v19';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'audio/bgm.mp3',
  BASE + 'title/munji-royal.webp',
  BASE + 'title/munji-face.webp',
  BASE + 'title/title-heavy.ttf',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'pieces/abyssinian/bishop.webp',
  BASE + 'pieces/abyssinian/king.webp',
  BASE + 'pieces/abyssinian/knight.webp',
  BASE + 'pieces/abyssinian/pawn.webp',
  BASE + 'pieces/abyssinian/queen.webp',
  BASE + 'pieces/abyssinian/rook.webp',
  BASE + 'pieces/ameshort/bishop.webp',
  BASE + 'pieces/ameshort/king.webp',
  BASE + 'pieces/ameshort/knight.webp',
  BASE + 'pieces/ameshort/pawn.webp',
  BASE + 'pieces/ameshort/queen.webp',
  BASE + 'pieces/ameshort/rook.webp',
  BASE + 'pieces/bengal/bishop.webp',
  BASE + 'pieces/bengal/king.webp',
  BASE + 'pieces/bengal/knight.webp',
  BASE + 'pieces/bengal/pawn.webp',
  BASE + 'pieces/bengal/queen.webp',
  BASE + 'pieces/bengal/rook.webp',
  BASE + 'pieces/calico/bishop.webp',
  BASE + 'pieces/calico/king.webp',
  BASE + 'pieces/calico/knight.webp',
  BASE + 'pieces/calico/pawn.webp',
  BASE + 'pieces/calico/queen.webp',
  BASE + 'pieces/calico/rook.webp',
  BASE + 'pieces/cheese/bishop.webp',
  BASE + 'pieces/cheese/king.webp',
  BASE + 'pieces/cheese/knight.webp',
  BASE + 'pieces/cheese/pawn.webp',
  BASE + 'pieces/cheese/queen.webp',
  BASE + 'pieces/cheese/rook.webp',
  BASE + 'pieces/dust/bishop.webp',
  BASE + 'pieces/dust/king.webp',
  BASE + 'pieces/dust/knight.webp',
  BASE + 'pieces/dust/pawn.webp',
  BASE + 'pieces/dust/queen.webp',
  BASE + 'pieces/dust/rook.webp',
  BASE + 'pieces/mackerel/bishop.webp',
  BASE + 'pieces/mackerel/king.webp',
  BASE + 'pieces/mackerel/knight.webp',
  BASE + 'pieces/mackerel/pawn.webp',
  BASE + 'pieces/mackerel/queen.webp',
  BASE + 'pieces/mackerel/rook.webp',
  BASE + 'pieces/persian/bishop.webp',
  BASE + 'pieces/persian/king.webp',
  BASE + 'pieces/persian/knight.webp',
  BASE + 'pieces/persian/pawn.webp',
  BASE + 'pieces/persian/queen.webp',
  BASE + 'pieces/persian/rook.webp',
  BASE + 'pieces/ragdoll/bishop.webp',
  BASE + 'pieces/ragdoll/king.webp',
  BASE + 'pieces/ragdoll/knight.webp',
  BASE + 'pieces/ragdoll/pawn.webp',
  BASE + 'pieces/ragdoll/queen.webp',
  BASE + 'pieces/ragdoll/rook.webp',
  BASE + 'pieces/tuxedo/bishop.webp',
  BASE + 'pieces/tuxedo/king.webp',
  BASE + 'pieces/tuxedo/knight.webp',
  BASE + 'pieces/tuxedo/pawn.webp',
  BASE + 'pieces/tuxedo/queen.webp',
  BASE + 'pieces/tuxedo/rook.webp',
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

  // 온라인 친구 대전은 정적 호스팅에 없다 — 404 를 그대로 돌려준다
  if (url.pathname.indexOf(BASE + 'api/') === 0) return;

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
