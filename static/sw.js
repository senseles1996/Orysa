/* Orysa service worker: офлайн-оболонка.
   Статика — stale-while-revalidate (оновлення доїжджають),
   сторінки — network-first з офлайн-заглушкою.
   Приватні дані (повідомлення, налаштування) свідомо не кешуємо. */
const CACHE = "orysa-shell-v6";
const SHELL = [
  "/static/styles.css",
  "/static/app.js",
  "/static/manifest.json",
  "/static/icon-192.png",
  "/static/icon-512.png",
  "/static/orysa-infinity.svg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      // Не addAll: один недоступний файл не має вбивати весь SW.
      .then((cache) => Promise.all(
        SHELL.map((path) => cache.add(path).catch(() => {}))))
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

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin) {
    return;
  }
  if (url.pathname.startsWith("/static/models/") ||
      url.pathname === "/static/avatar3d.js") {
    return;
  }
  if (url.pathname.startsWith("/static/")) {
    // Stale-while-revalidate: одразу з кешу, у фоні — свіжа версія,
    // щоб оновлення app.js/styles.css доїжджали до користувачів.
    if (url.searchParams.has("v")) {
      // Версіонований URL незмінний (immutable на сервері): cache-first
      // за точним URL, старі версії того ж файла прибираємо, щоб
      // Cache Storage не ріс на кожен деплой.
      event.respondWith(
        caches.match(event.request).then((cached) => cached ||
          fetch(event.request).then((response) => {
            if (response.ok) {
              const copy = response.clone();
              caches.open(CACHE).then((cache) => cache.keys()
                .then((keys) => Promise.all(keys
                  .filter((key) => {
                    const keyUrl = new URL(key.url);
                    return keyUrl.pathname === url.pathname &&
                      keyUrl.search !== url.search;
                  })
                  .map((key) => cache.delete(key))))
                .then(() => cache.put(event.request, copy)));
            }
            return response;
          }))
      );
      return;
    }
    event.respondWith(
      caches.match(url.pathname).then((cached) => {
        const network = fetch(event.request).then((response) => {
          if (response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put(url.pathname, copy));
          }
          return response;
        }).catch(() => cached);
        return cached || network;
      })
    );
    return;
  }
  if (event.request.mode === "navigate") {
    // /offline is rendered for a signed-in viewer. Never put its HTML
    // in a shared cache. An empty href retries this GET, including its query.
    event.respondWith(fetch(event.request).catch(() => offlinePage(event.request)));
  }
});

self.addEventListener("push", (event) => {
  // Tickle-push без payload. Спершу питаємо /api/poll (куки сесії): якщо
  // зараз дзвонять — показуємо дзвінок з ім'ям і діями, інакше загальне
  // сповіщення. Сповіщення показуємо завжди (userVisibleOnly).
  const generic = () => self.registration.showNotification("Orysa", {
    body: "У вас є нове сповіщення",
    icon: "/static/icon-192.png",
    badge: "/static/icon-192.png",
    data: { url: "/notifications" },
  });
  event.waitUntil(
    fetch("/api/poll", { credentials: "same-origin", cache: "no-store",
        headers: { "Accept": "application/json" } })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const call = data && data.incoming && data.incoming[0];
        if (!call || !Number.isSafeInteger(call.id) || call.id <= 0) return generic();
        const uk = (self.navigator.language || "").startsWith("uk");
        const kinds = uk
          ? { audio: "Голосовий дзвінок", video: "Відеодзвінок", avatar: "Дзвінок в аватар-режимі" }
          : { audio: "Voice call", video: "Video call", avatar: "Avatar call" };
        return self.registration.showNotification(String(call.name || call.from).slice(0, 60), {
          body: kinds[call.mode] || (uk ? "Вхідний дзвінок" : "Incoming call"),
          icon: "/static/icon-192.png",
          badge: "/static/icon-192.png",
          tag: "call-" + call.id,
          renotify: true,
          requireInteraction: true,
          vibrate: [300, 150, 300, 150, 300],
          actions: [
            { action: "answer", title: uk ? "Прийняти" : "Answer" },
            { action: "decline", title: uk ? "Відхилити" : "Decline" },
          ],
          data: { url: "/calls/" + encodeURIComponent(call.from) + "?incoming=" +
                  call.id + "&mode=" + encodeURIComponent(call.mode), callId: call.id },
        });
      })
      .catch(generic)
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const note = event.notification.data || {};
  // «Відхилити» не відкриває застосунок: CSRF-токен є лише на сторінці,
  // тому просто закриваємо; виклик сам завершиться як пропущений.
  if (event.action === "decline" && note.callId) return;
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
