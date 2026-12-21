/* 🏛️ 역사 아지트 — service worker
   범위: /happystudy/history/
   · 페이지는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · data-kr.js · data-world.js · 그림 · 폰트는 캐시를 바로 주고 뒤에서 갱신합니다.
     (사건·퀴즈를 고쳐 올려도 다음에 열 때 새 내용이 됩니다.)
   · 데이터를 크게 바꾸면 CACHE 이름의 번호를 올려 주세요. */
/* v1.4 (2026-12-21): 약점 집중 복습 · 같은 시대 나란히 비교 · A4 요약·확인 퀴즈 PDF 추가 → 캐시 history-v5 */
const BASE = new URL('./', self.location.href).pathname;  // 배포(/happystudy/history/)·로컬 모두 대응
const CACHE = 'history-v5';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'data-kr.js',
  BASE + 'data-world.js',
  BASE + 'data-compare.js',
  BASE + 'title-attic.jpg',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'icons/icon-180.png',
  BASE + 'fonts/pretendard-var.woff',
  BASE + 'fonts/jua.woff',
  BASE + 'fonts/black-han-sans.woff'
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
      .filter((k) => k !== CACHE && k.indexOf('history') === 0)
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
