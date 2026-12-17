/* 한자 · 사자성어 · 중국어 — service worker
   범위: /happystudy/hanja-chinese/
   · 페이지(index.html)는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · 아이콘·매니페스트 등 정적 파일은 캐시 우선 + 뒤에서 갱신. */
const BASE = '/happystudy/hanja-chinese/';
const CACHE = 'hanja-chinese-v23';
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  // 2026-12-14: 홈 '한자 아지트' 3D 장면·카드 아이콘·폰트도 오프라인에 남긴다
  BASE + 'assets/scene-cat-c.webp',
  BASE + 'assets/icon-books.webp',
  BASE + 'assets/icon-pad.webp',
  BASE + 'assets/icon-scroll.webp',
  BASE + 'assets/icon-racer.webp',
  // HS-25: CSS가 요청하는 .woff와 사전 저장 경로를 맞춘다(오프라인에서 글꼴 누락)
  BASE + 'fonts/jua-400.woff',
  BASE + 'fonts/black-han-sans.woff',
  // 2026-12-15(v18): 1,800자·어문회 배정 범위·약자·HSK 3.0 1,000단어·모의고사 데이터도 오프라인에 남긴다
  BASE + 'data-hanja.js',
  BASE + 'data-official.js',
  BASE + 'data-yakja.js',
  BASE + 'data-hsk.js',
  BASE + 'data-exam.js',
  BASE + 'data-rest.js',
  // 2026-12-17(v21): 오프라인 필순(획순) 애니메이션 데이터 + 라이선스 원문
  BASE + 'data-strokes.js',
  BASE + 'ARPHICPL.TXT',
  BASE + 'ARPHICPL.js',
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
      .filter((k) => k !== CACHE && k.indexOf('hanja-chinese') === 0)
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
      return network;
    })
  );
});
