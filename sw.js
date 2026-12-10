/* 고양이 체스 — service worker (cache-first, network fallback) */
const CACHE = 'cat-chess-v1';
const PRECACHE = [
  './', './index.html', './manifest.webmanifest', './icons/icon-192.png',
  './icons/icon-512.png', './pieces/ameshort_bishop.png', './pieces/ameshort_king.png',
  './pieces/ameshort_knight.png', './pieces/ameshort_pawn.png', './pieces/ameshort_queen.png',
  './pieces/ameshort_rook.png', './pieces/b_bishop.png', './pieces/b_king.png',
  './pieces/b_knight.png', './pieces/b_pawn.png', './pieces/b_queen.png', './pieces/b_rook.png',
  './pieces/calico_bishop.png', './pieces/calico_king.png', './pieces/calico_knight.png',
  './pieces/calico_pawn.png', './pieces/calico_queen.png', './pieces/calico_rook.png',
  './pieces/cheese_bishop.png', './pieces/cheese_king.png', './pieces/cheese_knight.png',
  './pieces/cheese_pawn.png', './pieces/cheese_queen.png', './pieces/cheese_rook.png',
  './pieces/cow_bishop.png', './pieces/cow_king.png', './pieces/cow_knight.png',
  './pieces/cow_pawn.png', './pieces/cow_queen.png', './pieces/cow_rook.png',
  './pieces/hero.jpg', './pieces/mackerel_bishop.png', './pieces/mackerel_king.png',
  './pieces/mackerel_knight.png', './pieces/mackerel_pawn.png', './pieces/mackerel_queen.png',
  './pieces/mackerel_rook.png', './pieces/munchkin_bishop.png', './pieces/munchkin_king.png',
  './pieces/munchkin_knight.png', './pieces/munchkin_pawn.png', './pieces/munchkin_queen.png',
  './pieces/munchkin_rook.png', './pieces/ragdoll_bishop.png', './pieces/ragdoll_king.png',
  './pieces/ragdoll_knight.png', './pieces/ragdoll_pawn.png', './pieces/ragdoll_queen.png',
  './pieces/ragdoll_rook.png', './pieces/w_bishop.png', './pieces/w_king.png',
  './pieces/w_knight.png', './pieces/w_pawn.png', './pieces/w_queen.png', './pieces/w_rook.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.all(
        PRECACHE.map((url) => cache.add(new Request(url, { cache: 'reload' })).catch(() => null))
      ))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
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
      caches.match('./index.html').then((hit) => hit || fetch(req).catch(() => caches.match('./')))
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
