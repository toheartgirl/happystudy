/* 한글 맞춤법 · 받아쓰기 — service worker
   범위: /happystudy/korean-spelling/
   · 페이지(index.html)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · data.js·아이콘·매니페스트는 캐시를 바로 주고, 뒤에서 새 파일로 갱신합니다
     (문장·문제를 고쳐 올려도 다음에 열 때 새 내용이 됩니다). */
const BASE = '/happystudy/korean-spelling/';
const CACHE = 'korean-spelling-v15b';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'data.js',
  BASE + 'munji-study.webp',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'fonts/pretendard-var.woff2',
  BASE + 'fonts/jua-400.woff2',
  BASE + 'fonts/dahaeng.woff2',
  BASE + 'fonts/godik.woff2',
  BASE + 'fonts/junghak.woff2',
  BASE + 'fonts/cheolpil.woff2',
  BASE + 'fonts/bareun.woff2',
  BASE + 'fonts/dasi.woff2',
  BASE + 'fonts/bisang.woff2',
  BASE + 'fonts/anssang.woff2',
  BASE + 'fonts/ttobak.woff2',
  BASE + 'fonts/gaegu.woff2',
  BASE + 'fonts/yeonae.woff2',
  BASE + 'fonts/harabeoji.woff2',
  BASE + 'fonts/somi.woff2',
  BASE + 'fonts/jangmi.woff2',
  BASE + 'fonts/gounbam.woff2',
  BASE + 'fonts/pen.woff2',
  BASE + 'fonts/mini.woff2',
  BASE + 'fonts/siu.woff2',
  BASE + 'fonts/himelody.woff2',
  BASE + 'fonts/beomsom.woff2',
  BASE + 'fonts/dongdong.woff2',
  BASE + 'fonts/monggeul.woff2',
  BASE + 'fonts/gippeum.woff2'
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
      .filter((k) => k !== CACHE && k.indexOf('korean-spelling') === 0)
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
      }).catch(() => hit || caches.match(BASE + 'index.html'));
      return hit || net;
    })
  );
});
