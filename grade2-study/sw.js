/* 초2 국어·통합 공부방 — service worker
   범위: /happystudy/grade2-study/
   · 페이지(index.html)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · 아이콘·매니페스트 등 정적 파일은 캐시 우선 + 뒤에서 갱신. */
const BASE = '/happystudy/grade2-study/';
const CACHE = 'grade2-study-v5';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'munji-study.webp',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',,
  BASE + 'fonts/pretendard-var.woff2',
  BASE + 'fonts/jua-400.woff2',
  BASE + 'fonts/gaegu-400.woff2'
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
      .filter((k) => k !== CACHE && k.indexOf('grade2-study-') === 0)
      .map((k) => caches.delete(k)));
    await precache();
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf(BASE) !== 0) return;

  // 페이지 이동: 네트워크 우선(2.5초), 실패하면 캐시
  if (req.mode === 'navigate') {
    const isAppPage = (url.pathname === BASE || url.pathname === BASE + 'index.html');
    if (!isAppPage) return;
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
      return network.catch(() => hit || Response.error());
    })
  );
});
