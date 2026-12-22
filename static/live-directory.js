// Only the server decides which rooms are visible. Reconcile its cards without
// touching the open setup sheet, title draft, external schedules or nav.
(() => {
  const grid = document.querySelector(".live-grid[data-revision]");
  const total = document.querySelector("[data-live-total]");
  if (!grid || !total) return;

  function update(snapshot) {
    const next = document.createElement("template");
    next.innerHTML = snapshot.items;
    const rooms = [...next.content.children];
    const ids = new Set(rooms.map(room => room.dataset.room));
    const previous = [...grid.children];
    const anchor = scrollY > 80 && (previous.find(room =>
      ids.has(room.dataset.room) && room.getBoundingClientRect().bottom > 80
    ) || document.querySelector(".live-public"));
    const top = anchor && anchor.getBoundingClientRect().top;
    const focused = document.activeElement.closest(".live-card");
    const old = new Map(previous.map(room => [room.dataset.room, room]));
    for (const room of previous) {
      if (!ids.has(room.dataset.room)) room.remove();
    }
    // Rooms are listed newest first. Do not detach a retained link (focus)
    // or discard a painted canvas just because a message count changed.
    rooms.forEach((room, index) => {
      const existing = old.get(room.dataset.room);
      if (!existing || !room.dataset.room) {
        if (existing) existing.replaceWith(room);
        else grid.insertBefore(room, grid.children[index] || null);
        return;
      }
      const link = existing.querySelector("a");
      const fresh = room.querySelector("a");
      const image = link.querySelector("canvas");
      const replacement = fresh.querySelector("canvas");
      if (["picture", "studioPreview", "initials"].some(k => image.dataset[k] !== replacement.dataset[k]))
        image.replaceWith(replacement);
      if (link.getAttribute("aria-label") !== fresh.getAttribute("aria-label")) {
        link.setAttribute("aria-label", fresh.getAttribute("aria-label"));
        link.href = fresh.href;
        for (const part of [".person-overlay", ".live-chat-count"])
          link.querySelector(part).replaceWith(fresh.querySelector(part));
      }
    });
    grid.dataset.revision = snapshot.revision;
    if (total.textContent !== snapshot.label) total.textContent = snapshot.label;
    initPosters(grid);
    if (focused && !focused.isConnected)
      (grid.querySelector("a") || document.querySelector(".live-switch [aria-current]"))?.focus({preventScroll:true});
    if (anchor?.isConnected)
      window.scrollBy({top:anchor.getBoundingClientRect().top - top, behavior:"instant"});
  }

  let timer, pending, away = false;
  const cadence = navigator.connection?.saveData ? 45000 : 15000;
  let delay = cadence;
  const visible = () => !away && !document.hidden && navigator.onLine !== false;
  function schedule(ms) {
    clearTimeout(timer);
    if (visible() && !pending) timer = setTimeout(refresh, ms);
  }
  async function refresh() {
    if (!visible() || pending) return;
    const request = pending = new AbortController();
    const deadline = setTimeout(() => request.abort(), 8000);
    try {
      const response = await fetch("/live?directory=1", {
        cache:"no-store", signal:request.signal, redirect:"error",
        headers:{Accept:"application/json", "X-Orysa-Live":grid.dataset.revision}
      });
      if (!response.ok) throw Error();
      const data = await response.json();
      if (pending !== request || !visible()) return;
      if (data.viewer !== grid.dataset.viewer) {
        // A sign-out or account switch invalidates this viewer's permissions.
        location.reload();
        return;
      }
      if (data.revision !== grid.dataset.revision) update(data);
      delay = cadence;
    } catch {
      if (pending === request) delay = Math.min(delay * 2, 90000);
    } finally {
      clearTimeout(deadline);
      if (pending === request) {
        pending = null;
        schedule(delay);
      }
    }
  }
  function pause() {
    clearTimeout(timer);
    pending?.abort();
    pending = null;
  }
  document.addEventListener("visibilitychange", () => document.hidden ? pause() : schedule(0));
  window.addEventListener("offline", pause);
  window.addEventListener("online", () => schedule(0));
  window.addEventListener("pagehide", () => { away = true; pause(); });
  window.addEventListener("pageshow", e => {
    away = false;
    if (e.persisted) schedule(0);
  });
  schedule(delay);
})();
