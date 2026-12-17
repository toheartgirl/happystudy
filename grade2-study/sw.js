/* 이 앱은 초등 공부방(/happystudy/elementary/)으로 합쳐졌습니다.
   옛 캐시를 지우고, 들어오는 모든 이동을 새 공부방으로 넘깁니다. */
const TARGET = new URL('../elementary/', self.location.href).href;
const PREFIX = 'grade2-study-';
self.addEventListener('install', (e) => { self.skipWaiting(); });
self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.indexOf(PREFIX) === 0).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', (e) => {
  if (e.request.mode === 'navigate') {
    e.respondWith(Response.redirect(TARGET, 302));
  }
});
