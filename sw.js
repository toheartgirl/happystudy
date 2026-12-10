/* 해피스터디 — 옛 서비스워커 정리용 (kill switch)
   예전에 /happystudy/ 루트에서 등록된 '고양이 체스' 서비스워커가
   캐시된 체스 화면을 계속 보여주지 않도록, 이 파일이 대신 등록되면
   캐시를 모두 지우고 스스로 등록을 해제합니다. */
self.addEventListener('install', () => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
      .then(() => self.registration.unregister())
      .then(() => self.clients.matchAll({ type: 'window' }))
      .then((clients) => {
        clients.forEach((client) => {
          if ('navigate' in client) client.navigate(client.url).catch(() => {});
        });
      })
      .catch(() => {})
  );
});

self.addEventListener('fetch', () => {});
