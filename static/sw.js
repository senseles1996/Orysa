/* Orysa service worker: офлайн-оболонка.
   Статика — stale-while-revalidate (оновлення доїжджають),
   сторінки — network-first з офлайн-заглушкою.
   Приватні дані (повідомлення, налаштування) свідомо не кешуємо. */
// The root worker is rendered for the same revision as the served HTML.
const CACHE = "orysa-shell-__SW_VERSION__";
const SHELL = [
  "/static/styles.css?v=__SW_VERSION__",
  "/static/app.js?v=__SW_VERSION__",
  "/static/manifest.json",
  "/static/icon-192.png",
  "/static/icon-512.png",
  "/static/orysa-infinity.svg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      // Не addAll: один недоступний файл не має вбивати весь SW.
      // cache:"reload": оболонка тягнеться повз HTTP-кеш, інакше в новий
      // кеш могла потрапити вчорашня копія файла з max-age.
      .then((cache) => Promise.all(
        SHELL.map((path) => cache.add(
          new Request(path, { cache: "reload" })).catch(() => {}))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key.startsWith("orysa-shell-") && key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

function offlinePage(request) {
  const language = request.headers.get("Accept-Language") || self.navigator.language || "uk";
  const en = /^en(?:-|,|;|$)/i.test(language);
  return new Response(`<!doctype html>
<html lang="${en ? "en" : "uk"}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${en ? "Orysa offline" : "Orysa офлайн"}</title>
<style>
  :root { color-scheme:dark light; --bg:#0c0a16; --text:#faf8ff; --muted:#ccc5dd; --glow:#352061; }
  @media(prefers-color-scheme: light) {
    :root { --bg:#faf8ff; --text:#20172f; --muted:#50465e; --glow:#e9dcff; }
  }
  body { margin:0; min-height:100vh; min-height:100dvh; display:grid; place-items:center;
    background:radial-gradient(ellipse at 50% 30%,var(--glow),transparent 60%),var(--bg);
    color:var(--text); font:1rem/1.5 system-ui,sans-serif; text-align:center; }
  main { max-width:21rem; margin:max(24px,env(safe-area-inset-top)) 24px max(24px,env(safe-area-inset-bottom));
    overflow-wrap:anywhere; }
  strong { display:flex; align-items:center; justify-content:center; gap:.3em; font-size:1.5rem; letter-spacing:-.05em; }
  strong::before { content:""; width:2em; height:1em; background:url(/static/orysa-infinity.svg) center/contain no-repeat; }
  h1 { margin:1.25em 0 .35em; font-size:clamp(1.45rem,6.5vw,2rem); line-height:1.2; letter-spacing:-.035em; }
  p { margin:0 0 1.75rem; color:var(--muted); }
  a { display:block; padding:14px 24px; border-radius:28px; color:white; font-weight:650; text-decoration:none;
    background:linear-gradient(120deg,#7442d9,#5b26bc); box-shadow:0 8px 30px #6527dd38; }
  a:focus-visible { outline:3px solid var(--text); outline-offset:5px; }
</style>
<main><strong>Orysa</strong>
<h1>${en ? "You’re offline" : "Ви офлайн"}</h1>
<p>${en ? "Check your connection and try opening this page again." : "Перевірте з’єднання з інтернетом і відкрийте цю сторінку ще раз."}</p>
<a href="">${en ? "Try again" : "Спробувати знову"}</a></main></html>`, {
    status: 503,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'",
      "Referrer-Policy": "no-referrer"
    }
  });
}

// Dynamic public shell entries: bounded by transfer size/count, independent
// of the browser HTTP cache. Keep the offline shell even under a cache quota.
const MAX_DYNAMIC_ENTRIES = 96;
const MAX_TRANSFER_BYTES = 2 * 1024 * 1024;
const MAX_DYNAMIC_TRANSFER_BYTES = 24 * 1024 * 1024;
const pending = new Map();
const pinned = new Set(SHELL.map(path => new URL(path, self.location.origin).href));
let writes = Promise.resolve();
function publicStatic(response, versioned) {
  const control = response.headers.get("Cache-Control") || "";
  const vary = response.headers.get("Vary") || "";
  const length = Number(response.headers.get("Content-Length"));
  const type = response.headers.get("Content-Type") || "";
  return response.status === 200 && !response.redirected &&
    !/^text\/html\b/i.test(type) &&
    /(?:^|,)\s*public\s*(?:,|$)/i.test(control) &&
    !/\b(?:private|no-store|no-cache)\b/i.test(control) &&
    (!versioned || /\bimmutable\b/i.test(control)) &&
    (!vary || vary.toLowerCase().trim() === "accept-encoding") &&
    Number.isSafeInteger(length) && length > 0 && length <= MAX_TRANSFER_BYTES;
}
function remember(cache, request, response) {
  // Serialise pruning/writes so concurrent completed requests cannot overgrow
  // the limit. Cache errors must never turn a network success into a failure.
  const work = writes.then(async () => {
    const keys = await cache.keys();
    const url = new URL(request.url);
    for (const key of keys) {
      const old = new URL(key.url);
      if (old.pathname === url.pathname && old.search !== url.search && !pinned.has(key.url))
        await cache.delete(key);
    }
    const dynamic = (await cache.keys()).filter(key => !pinned.has(key.url) && key.url !== request.url);
    if (!pinned.has(request.url)) {
      const entries = [];
      let total = Number(response.headers.get("Content-Length"));
      for (const key of dynamic) {
        const existing = await cache.match(key);
        const size = Number(existing?.headers.get("Content-Length"));
        if (!Number.isSafeInteger(size) || size <= 0 || size > MAX_TRANSFER_BYTES) {
          await cache.delete(key);
          continue;
        }
        total += size;
        entries.push({key,size});
      }
      while (entries.length && (entries.length >= MAX_DYNAMIC_ENTRIES || total > MAX_DYNAMIC_TRANSFER_BYTES)) {
        const entry = entries.shift();
        await cache.delete(entry.key);
        total -= entry.size;
      }
    }
    await cache.put(request, response);
  });
  writes = work.catch(() => {});
  return writes;
}
self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  if (request.headers.has("Range") || request.headers.has("Authorization") ||
      /\.(?:mp4|webm|mp3|wav|m4a|ogg|usdz|glb|wasm|m3u8|ts)$/i.test(url.pathname) ||
      url.pathname.startsWith("/static/models/") ||
      url.pathname === "/static/avatar3d.js") return;
  if (url.pathname.startsWith("/static/")) {
    if (request.cache === "no-store" || request.cache === "reload" ||
        url.pathname === "/static/sw.js" ||
        !/\.(?:js|css|json|svg|png|jpe?g|webp|ico|woff2?)$/i.test(url.pathname)) return;
    // Never collapse arbitrary query parameters or keep a stale revision
    // under an immutable-looking URL. Only the served shell revision qualifies.
    const versioned = url.searchParams.has("v");
    if (url.search && (!versioned || Array.from(url.searchParams).length !== 1 ||
        url.searchParams.get("v") !== "__SW_VERSION__")) return;
    const result = (async () => {
      const cache = await caches.open(CACHE).catch(() => null);
      const cached = await cache?.match(request).catch(() => null);
      if (cached && versioned) return {response:cached};
      const fetchOne = () => fetch(request).then(response => ({
        response,
        write: cache && publicStatic(response, versioned)
          ? remember(cache, request, response.clone()) : undefined
      }));
      // Share only successful public immutable cache entries, never a raw
      // network response. Non-cacheable (including private) responses stay
      // independent even if the URL matches.
      const networkKey = JSON.stringify([request.url, request.mode, request.credentials,
        request.destination, request.integrity, request.cache, request.redirect]);
      if (cache && versioned) {
        const existing = pending.get(networkKey);
        if (existing) {
          await existing.catch(() => {});
          const shared = await cache.match(request).catch(() => null);
          if (shared) return {response:shared};
          return fetchOne();
        }
        const network = fetchOne();
        const settled = network.then(value => value.write).catch(() => {});
        pending.set(networkKey, settled);
        settled.then(() => { if (pending.get(networkKey) === settled) pending.delete(networkKey); });
        return network;
      }
      const network = fetchOne();
      if (cached) return {response:cached, write:network.then(value => value.write).catch(() => {})};
      return network;
    })();
    event.respondWith(result.then(value => value.response));
    // SW can be suspended immediately after respondWith settles. Keep cache
    // maintenance alive without making visible cache hits await the network.
    event.waitUntil(result.then(value => value.write).catch(() => {}));
    return;
  }
  if (request.mode === "navigate") {
    // /offline is rendered for a signed-in viewer. Never put its HTML
    // in a shared cache. An empty href retries this GET, including its query.
    event.respondWith(fetch(request).catch(() => offlinePage(request)));
  }
});

self.addEventListener("push", (event) => {
  // Tickle-push без payload: показуємо загальне сповіщення Orysa.
  event.waitUntil(
    self.registration.showNotification("Orysa", {
      body: "У вас є нове сповіщення",
      icon: "/static/icon-192.png",
      badge: "/static/icon-192.png",
      data: { url: "/notifications" },
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data && event.notification.data.url)
    || "/notifications";
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true })
      .then((windows) => {
        for (const win of windows) {
          if (new URL(win.url).origin === self.location.origin) {
            // navigate може відхилитись для некерованої вкладки —
            // фокус все одно має спрацювати.
            return Promise.resolve(win.navigate(url)).catch(() => {})
              .then(() => win.focus());
          }
        }
        return clients.openWindow(url);
      })
  );
});
