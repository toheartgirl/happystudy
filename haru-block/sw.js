/* ⏰ 하루 블록 (Haru Block) — service worker
   범위: /happystudy/haru-block/
   · 페이지 이동은 온라인이면 새로 받고(2.5초 제한), 오프라인이면 캐시로 엽니다.
   · 그 밖의 같은 출처 파일(스크립트·폰트·아이콘·peerjs)은 캐시를 먼저 주고 뒤에서 갱신합니다.
   · 파일을 고쳐 올리면 CACHE 이름의 번호를 올려 주세요. */
const BASE = new URL('./', self.location.href).pathname;  // 배포(/happystudy/haru-block/)·로컬 모두 대응
const CACHE = 'haru-block-v2';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'phrases.js',
  BASE + 'app.js',
  BASE + 'vendor/peerjs.min.js',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-180.png',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'fonts/pretendard-var.woff',
  BASE + 'fonts/jua.woff'
];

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
    // 새 캐시를 먼저 채운 뒤에만 옛 haru-block 캐시를 지운다
    const ready = await precache();
    if (ready) {
      const keys = await caches.keys();
      await Promise.all(keys
        .filter((k) => k !== CACHE && k.indexOf('haru-block') === 0)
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

  // 그 밖의 같은 출처 파일: 캐시 먼저 주고, 뒤에서 갱신
  event.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit || Response.error());
      return hit || net;
    })
  );
});
