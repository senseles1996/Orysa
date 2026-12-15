/* Orysa service worker: офлайн-оболонка.
   Статика — stale-while-revalidate (оновлення доїжджають),
   сторінки — network-first з офлайн-заглушкою.
   Приватні дані (повідомлення, налаштування) свідомо не кешуємо. */
// __SW_VERSION__ підставляє сервер (serve_sw в app.py): це версія
// статики поточного деплою. Кожен деплой = нове ім'я кешу, тож activate
// нижче викидає оболонку попередньої версії, а не тримає її тижнями.
const CACHE = "orysa-shell-__SW_VERSION__";
const SHELL = [
  "/static/styles.css?v=__SW_VERSION__",
  "/static/app.js?v=__SW_VERSION__",
  "/static/manifest.json",
  "/static/icon-192.png",
  "/static/icon-512.png",
  "/offline",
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
        keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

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
    event.respondWith(
      fetch(event.request).catch(() => caches.match("/offline")
        .then((page) => page || new Response(
          "Orysa офлайн. Перевірте з'єднання й спробуйте ще раз.",
          { headers: { "Content-Type": "text/plain; charset=utf-8" } })))
    );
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
