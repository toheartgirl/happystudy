/* ⏰ 하루 블록 (Haru Block) — service worker
   범위: /happystudy/haru-block/
   · 페이지 이동과 앱 코드(index.html·app.js·phrases.js)는 네트워크 우선(2초 제한) —
     온라인이면 앱을 열기만 해도 항상 최신 버전을 바로 받고, 실패하면 캐시로 엽니다.
   · 그 밖의 같은 출처 파일(폰트·아이콘·peerjs)은 캐시를 먼저 주고 뒤에서 갱신합니다.
   · 파일을 고쳐 올리면 CACHE 이름의 번호를 올려 주세요. */
const BASE = new URL('./', self.location.href).pathname;  // 배포(/happystudy/haru-block/)·로컬 모두 대응
const CACHE = 'haru-block-v5';
const NET_TIMEOUT = 2000;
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
// 앱 코드 파일: 네트워크 우선(2초 타임아웃 → 실패 시 캐시 폴백)
const CODE_KEYS = [BASE, BASE + 'index.html', BASE + 'app.js', BASE + 'phrases.js'];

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

// 네트워크 우선: 2초 안에 응답이 오면 그대로 주고(캐시에 갱신), 늦거나 실패하면 캐시로 폴백.
function networkFirst(req, cacheKey) {
  return new Promise((resolve) => {
    let settled = false;
    let timer = 0;
    const finish = (res) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(res);
    };
    const fallback = () => {
      if (settled) return;
      caches.match(cacheKey).then((hit) => finish(hit || Response.error())).catch(() => finish(Response.error()));
    };
    timer = setTimeout(fallback, NET_TIMEOUT);
    // 브라우저 HTTP 캐시(예: GitHub Pages max-age)를 건너뛰고 진짜 네트워크에서 최신 파일을 받는다
    fetch(req, { cache: 'no-store' }).then((res) => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(cacheKey, copy)).catch(() => {});
      }
      finish(res);
    }).catch(() => fallback());
  });
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 페이지 이동: 네트워크 우선(2초), 실패하면 캐시(index.html)
  if (req.mode === 'navigate') {
    event.respondWith(networkFirst(req, BASE + 'index.html'));
    return;
  }

  // 앱 코드 파일(index.html·app.js·phrases.js): 네트워크 우선(2초), 실패하면 캐시
  const path = url.pathname;
  if (CODE_KEYS.indexOf(path) !== -1) {
    event.respondWith(networkFirst(req, (path === BASE) ? BASE + 'index.html' : path));
    return;
  }

  // 그 밖의 같은 출처 파일(폰트·아이콘·peerjs): 캐시 먼저 주고, 뒤에서 갱신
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
