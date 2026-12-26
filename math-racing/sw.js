/* 매쓰드릴레이싱100 — service worker
   범위: /happystudy/math-racing/
   · 페이지·음악(bgm)·효과음(sfx)·아이콘을 미리 받아 두어 인터넷 없이도 바로 달릴 수 있습니다.
   · 페이지는 온라인이면 새로 받고, 오프라인이면 캐시로 엽니다.
   · 정적 파일은 캐시 우선 + 뒤에서 조용히 갱신. */
const BASE = '/happystudy/math-racing/';
const CACHE = 'math-racing-v55';   /* v55: 오리지널 3D 차량 9대 교체(hd/cars 9대 L/M + hd/rear 9종 WebP 덮어쓰기 — 캐시 키를 v55로 올려 구버전 실차 이미지가 캐시에 남지 않게) · 108개 프리셋 ALL HD 배경 매핑 · hd/videos/ 는 프리캐시 제외(누를 때만 스트리밍, v54와 동일) */
const ASSETS = [
  BASE,
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'title-circuit.webp',
  BASE + 'three.min.js',
  BASE + 'peerjs.min.js',
  BASE + 'bgm/cute.mp3',
  BASE + 'bgm/drivingpop.mp3',
  BASE + 'bgm/exciting.mp3',
  BASE + 'bgm/happy.mp3',
  BASE + 'bgm/neon.mp3',
  BASE + 'bgm/rock.mp3',
  BASE + 'sfx/voice_cheer_big.mp3',
  BASE + 'sfx/voice_cheer_mid.mp3',
  BASE + 'sfx/voice_wow.mp3',
  BASE + 'sfx/voice_wow_big.mp3',
  // 2026-12-12: 홈화면 앱에서도 제목·본문 폰트가 나오도록 폰트 파일을 함께 받아 둔다
  BASE + 'fonts/pretendard-var.woff2',
  BASE + 'fonts/black-han-sans.woff2',
  BASE + 'fonts/jetbrains-mono.woff2',
  BASE + 'fonts/barlow-condensed-regular.woff2',
  BASE + 'fonts/barlow-condensed-semibold.woff2',
  BASE + 'fonts/barlow-condensed-bold.woff2',
  BASE + 'fonts/barlow-condensed-extrabold.woff2',
  BASE + 'fonts/barlow-condensed-black.woff2',
  BASE + 'fonts/barlow-condensed-bolditalic.woff2',
  BASE + 'fonts/barlow-condensed-extrabolditalic.woff2',
  BASE + 'fonts/barlow-condensed-blackitalic.woff2',
  // 2026-12-25 v51: HD 에셋 — M 티어 12장 + 후면 스프라이트 3장(합 864.8KB). L 티어는 정적 파일 캐시에 맡긴다.
  BASE + 'hd/bg/daylight-gp-m.webp', BASE + 'hd/bg/sunset-gp-m.webp', BASE + 'hd/bg/rain-night-gp-m.webp',
  BASE + 'hd/cars/car-02-truck-m.webp', BASE + 'hd/cars/car-03-suv-m.webp', BASE + 'hd/cars/car-04-sedan-m.webp',
  BASE + 'hd/cars/car-05-coupe-m.webp', BASE + 'hd/cars/car-06-sports-m.webp', BASE + 'hd/cars/car-07-race-m.webp',
  BASE + 'hd/cars/car-08-muscle-m.webp', BASE + 'hd/cars/car-09-ship-m.webp', BASE + 'hd/cars/car-10-goldf1-m.webp',
  BASE + 'hd/rear/rear-sports.webp', BASE + 'hd/rear/rear-race.webp', BASE + 'hd/rear/rear-goldf1.webp',
  // 2026-12-26 v52: assets2 HD 경기장 4종 M + 고양이 카트 3종 M + 후면 스프라이트 4종 (839,390B 추가 → HD 프리캐시 총 1,724,972B)
  BASE + 'hd/bg/desert-stadium-m.webp', BASE + 'hd/bg/neon-city-gp-m.webp', BASE + 'hd/bg/alpine-snow-gp-m.webp', BASE + 'hd/bg/sakura-spring-gp-m.webp',
  BASE + 'hd/cars/cat-toy-m.webp', BASE + 'hd/cars/cat-f1-m.webp', BASE + 'hd/cars/cat-bubble-m.webp',
  BASE + 'hd/rear/rear-truck.webp', BASE + 'hd/rear/rear-suv.webp', BASE + 'hd/rear/rear-coupe.webp', BASE + 'hd/rear/rear-muscle.webp',
  // 2026-12-26 v53: assets4 HD 경기장 4종 M + assets3 후면 스프라이트 5종 (715,978B 추가 → HD 프리캐시 총 2,440,950B)
  BASE + 'hd/bg/coral-coast-gp-m.webp', BASE + 'hd/bg/jungle-ruin-gp-m.webp', BASE + 'hd/bg/volcano-night-gp-m.webp', BASE + 'hd/bg/galaxy-arena-gp-m.webp',
  BASE + 'hd/rear/rear-cat-a.webp', BASE + 'hd/rear/rear-cat-b.webp', BASE + 'hd/rear/rear-cat-c.webp', BASE + 'hd/rear/rear-sedan.webp', BASE + 'hd/rear/rear-ship.webp',
];

async function precache() {
  const cache = await caches.open(CACHE);
  await Promise.all(
    ASSETS.map((url) => cache.add(new Request(url, { cache: 'reload' })).catch(() => null))
  );
}

self.addEventListener('install', (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // 이 앱의 옛 캐시만 정리 (다른 앱 캐시는 건드리지 않음)
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k !== CACHE && k.indexOf('math-racing-') === 0)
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
  if (url.pathname.indexOf(BASE) !== 0) return;

  // v54: 영상(hd/videos/*.mp4)은 SW 캐시를 거치지 않는다 — <video>의 Range(206) 요청을 그대로 네트워크로 넘겨
  //      탐색(seek)·부분 버퍼링이 자연스럽게 되게 하고, 브라우저 HTTP 캐시에 맡긴다. 프리캐시에도 넣지 않는다(16.1MB).
  //      포스터(*-poster.jpg)는 일반 200 응답이라 아래 캐시 우선 로직으로 한 번 본 것만 조용히 캐시된다(오프라인 목록용).
  if (url.pathname.indexOf(BASE + 'hd/videos/') === 0 && /\.mp4$/i.test(url.pathname)) return;

  // 페이지 이동: 네트워크 우선(2.5초), 실패하면 캐시
  // (앱 페이지에만 적용 — tester.html 같은 다른 문서를 index.html 로 덮어쓰지 않도록)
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

  // 음원은 Range 요청(206)이 올 수 있으니 온전한 200 응답만 캐시에 넣습니다.
  event.respondWith(
    caches.match(req, { ignoreVary: true }).then((hit) => {
      const network = fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === 'basic') {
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
