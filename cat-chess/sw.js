/* 고양이 체스 — service worker (cache-first, network fallback)
   범위: /happystudy/cat-chess/
   v53 (R52-01): 피드백 카드 자리를 미리 잡아 두어 — 오답(핵심 원리)·정답 해설·힌트가
   나타나도 작은 세로 화면(320×568·360×640)에서 체스판이 줄거나 튀지 않는다.
   v52: 매니페스트에 maskable 아이콘 추가(192·512, 안전 여백 70% 패딩으로 안드로이드 적응형 아이콘 잘림 방지) — 둥근 모서리·원형 마스크에서도 냥이 얼굴·왕관·기물 4개가 안전 영역 안에 들어온다. 앱 코드는 v51 그대로.
   v51: 배움 교실·명국 해설·공부대전 UI 고도화 — 타이포 위계·대비 4.5:1+·터치 44px+,
   틀렸을 때 '핵심 한 줄 원리'·정답 뒤 '왜 이 수가 정답일까요?' 해설 카드, 조사·해설 정정,
   중복이던 P302를 새 비숍 스큐어 문제로 교체, 공부대전 냥코치 문장 조사 정리.
   v50: 이슈 #4 Codex v49 재검수(R49-01~05) 명국 해설 수정 — 오페라 게임 2...d6(f8 비숍이 막힘,
   c8 대각선 열림)·6...Nf6(f3 퀸 경로를 막아 f7 간접 방어)·13.Rxd7(룩·퀸·나이트 모두 되잡기 가능)·
   14...Qe6(d7 룩을 대각선으로 수비), 사베드라 6.c8=R(퀸이면 ...Rc4+ 7.Qxc4 스테일메이트 명시),
   4수 체크메이트 함정 3...Nf6(퀸 공격일 뿐 f7 수비 아님)·레갈의 함정 4.Nc3(레갈) 해설 보정.
   v49: 배움 교실에 🏆 명국 따라 두기(세계 체스 명국 5선 — 한 수씩 ◀ 이전 / ▶ 다음 수,
   핵심 수는 판 위에서 직접 찾아 두기·승급 말 고르기, 냥코치 해설) +
   결과/복기 화면 📋 기보 복사(PGN·SAN 수순, 로컬 클립보드 전용).
   v48: 냥코치 전술·엔드게임 코칭 심화 — 포크·핀·스큐어·디스커버드 체크 감지,
   오프닝 원칙 체크리스트, 상황별 연습 시나리오(오프닝·킹+룩 메이트·폰 승급),
   전술 퍼즐 힌트 2단계(방향 → 칸), 키보드로 체스판 두기(CC-08).
   v47: 친구 대전 가로로 짧은 화면(740×360 등)에서 오른쪽 기둥의 남는 자리를 이모티콘+대사
   2열 칩 그리드가 채우고, 말풍선은 그리드 위 힌트 줄 자리에만 작게 뜬다.
   v46 (L45-01): 배움 교실·공부대전 가로로 짧은 화면(740×360 등)에서 판을 높이에 맞게 줄이고
   훈수 안내·조작 버튼을 오른쪽 기둥에 두어 64칸과 조작부를 스크롤 없이 한 화면에 보여 준다.
   v45: 배움 교실 대확장(전술 퍼즐 200 · 레슨 55스텝) + 공부대전(냥코치 무한 훈수 모드).
   v44 (R43-02): 필수 HTML(index.html·루트)이 새 캐시에 실제로 저장된 것을 확인한 뒤에만
   구 캐시를 삭제한다. 설치 중 503 등으로 필수 HTML 을 못 받으면 설치를 실패시켜
   정상 동작하던 구 캐시·구 워커를 그대로 둔다. 정상 연결이면 빠진 프리캐시 항목을 보충한다. */
const BASE = '/happystudy/cat-chess/';
const CACHE = 'cat-chess-v53';
const ESSENTIAL = [BASE, BASE + 'index.html'];
const PRECACHE = [
  BASE,
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'audio/bgm.mp3',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  BASE + 'icons/icon-maskable-192.png',
  BASE + 'icons/icon-maskable-512.png',
  BASE + 'title/munji-face.webp',
  BASE + 'title/munji-royal.webp',
  BASE + 'title/title-heavy.ttf',
  BASE + 'fonts/barlow-condensed-black.woff',
  BASE + 'fonts/barlow-condensed-bold.woff',
  BASE + 'fonts/barlow-condensed-regular.woff',
  BASE + 'fonts/barlow-condensed-semibold.woff',
  BASE + 'fonts/black-han-sans.woff',
  BASE + 'fonts/jetbrains-mono.woff',
  BASE + 'fonts/jua.woff',
  BASE + 'fonts/pretendard-var.woff',
  BASE + 'pieces/abyssinian.webp',
  BASE + 'pieces/ameshort.webp',
  BASE + 'pieces/angora.webp',
  BASE + 'pieces/bengal.webp',
  BASE + 'pieces/blackcat.webp',
  BASE + 'pieces/calico.webp',
  BASE + 'pieces/cheese.webp',
  BASE + 'pieces/classic_marble_b.webp',
  BASE + 'pieces/classic_marble_w.webp',
  BASE + 'pieces/classic_wood_b.webp',
  BASE + 'pieces/classic_wood_w.webp',
  BASE + 'pieces/dust.webp',
  BASE + 'pieces/mackerel.webp',
  BASE + 'pieces/persian.webp',
  BASE + 'pieces/ragdoll.webp',
  BASE + 'pieces/scottishfold.webp',
  BASE + 'pieces/tuxedo.webp',
];

/* 한 항목을 네트워크에서 받아(HTTP 캐시 우회) 성공(2xx)일 때만 캐시에 넣는다.
   503 같은 오류 응답은 캐시에 남기지 않는다. */
async function fetchAndPut(cache, url) {
  try {
    const res = await fetch(new Request(url, { cache: 'reload' }));
    if (res && res.ok) {
      await cache.put(url, res.clone());
      return true;
    }
  } catch (e) {}
  return false;
}

/* 필수 HTML(BASE·index.html)을 먼저 받고, 나머지 프리캐시 누락분을 받는다.
   이미 캐시에 있는 항목은 다시 받지 않는다. 필수 HTML 두 개가 모두 캐시에 있으면 true. */
async function precache() {
  const cache = await caches.open(CACHE);
  let essOk = true;
  for (const url of ESSENTIAL) {
    if (await cache.match(url)) continue;
    if (!(await fetchAndPut(cache, url))) essOk = false;
  }
  await Promise.all(
    PRECACHE.filter((u) => ESSENTIAL.indexOf(u) < 0).map(async (url) => {
      if (await cache.match(url)) return;
      await fetchAndPut(cache, url);
    })
  );
  return essOk && !!(await cache.match(BASE)) && !!(await cache.match(BASE + 'index.html'));
}

/* 정상 연결일 때 빠진 프리캐시 항목을 조용히 보충한다(너무 자주 돌지 않게 제한). */
let healRunning = false;
let lastHeal = 0;
async function healCache() {
  if (healRunning) return;
  const now = Date.now();
  if (now - lastHeal < 5000) return;
  lastHeal = now;
  healRunning = true;
  try {
    await precache();
  } catch (e) {}
  healRunning = false;
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    let ok = false;
    try { ok = await precache(); } catch (e) { ok = false; }
    if (!ok) {
      /* 필수 HTML 을 못 받았다 — 이번 새 캐시는 버리고 설치를 실패시킨다.
         구 워커와 구 캐시는 그대로 남아 오프라인 실행이 계속 된다. */
      try { await caches.delete(CACHE); } catch (e) {}
      throw new Error('cat-chess: essential HTML not cached');
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    let hasHtml = false;
    try {
      await precache();   // 설치 때 못 받은 파일이 있으면 여기서 한 번 더
      const cache = await caches.open(CACHE);
      hasHtml = !!(await cache.match(BASE)) && !!(await cache.match(BASE + 'index.html'));
    } catch (e) { hasHtml = false; }
    /* 새 캐시에 필수 HTML(index.html·루트)이 저장된 것이 확인된 뒤에만 구 캐시를 삭제한다. */
    if (hasHtml) {
      const keys = await caches.keys();
      await Promise.all(keys
        .filter((k) => k !== CACHE && k.indexOf('cat-chess') === 0)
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

  // 온라인 친구 대전은 정적 호스팅에 없다 — 404 를 그대로 돌려준다
  if (url.pathname.indexOf(BASE + 'api/') === 0) return;

  // 페이지 이동: 캐시된 index.html 우선, 없으면 네트워크 → 받은 HTML 을 캐시에 보충
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      const hit = await cache.match(BASE + 'index.html');
      if (hit) {
        try { event.waitUntil(healCache()); } catch (e) { healCache(); }   // 온라인이면 빠진 항목 보충
        return hit;
      }
      try {
        const res = await fetch(req);
        if (res && res.ok) {
          const p = url.pathname;
          if (p === BASE || p === BASE + 'index.html') {
            const c1 = res.clone(), c2 = res.clone();
            await Promise.all([
              cache.put(BASE, c1).catch(() => {}),
              cache.put(BASE + 'index.html', c2).catch(() => {}),
            ]);
          }
          try { event.waitUntil(healCache()); } catch (e) { healCache(); }
        }
        return res;
      } catch (e) {
        const alt = (await cache.match(BASE)) || (await cache.match(BASE + 'index.html'));
        if (alt) return alt;
        return Response.error();
      }
    })());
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
