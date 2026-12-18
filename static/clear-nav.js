(() => {
  const main = document.querySelector("main.container");
  if (!main) return;
  const uk = document.documentElement.lang === "uk";
  const path = location.pathname;
  // Peer tabs dissolve in place. Keep the existing push/pop for details and
  // never intercept a click, a hash target or browser history restoration.
  window.addEventListener("pagereveal", event => {
    const types = event.viewTransition?.types;
    const from = window.navigation?.activation?.from?.url;
    if (!types || !from || location.hash || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const previous = new URL(from);
    if (previous.origin !== location.origin || previous.hash || previous.pathname === path) return;
    const tabs = document.querySelectorAll("nav.bottom-nav:not([data-guest]) > a");
    const routes = Array.from(tabs, link => link.pathname);
    if (routes.includes(path) && routes.includes(previous.pathname)) types.add("orysa-tab");
  });
  if (/^\/(settings|notifications|groups|live|saved|wallet|looks|studio|drafts|trending|help|collections|missions|referrals)$/.test(path)) {
    main.classList.add("clear-detail");
  }
  // A secondary screen always has a safe fixed destination. Use browser Back
  // only for the matching entry so a filtered list keeps its scroll position.
  const back = document.querySelector("a.section-back");
  back?.addEventListener("click", event => {
    if (event.defaultPrevented || event.button || event.altKey || event.ctrlKey || event.shiftKey || event.metaKey) return;
    const nav = window.navigation;
    if (!nav?.canGoBack) return;
    const entry = nav.entries()[nav.currentEntry.index - 1];
    if (!entry?.url) return;
    const previous = new URL(entry.url);
    if (previous.origin !== location.origin || previous.pathname !== back.pathname) return;
    event.preventDefault();
    nav.back().finished.catch(() => location.assign(back.href));
  });
  if (path === "/groups") {
    const panel = main.querySelector("#new-community");
    if (panel && location.hash === "#new-community") panel.open = true;
  }
  if (path !== "/notifications") return;
  const list = main.querySelector(".activity-list");
  if (!list) return;
  const rows = [...list.querySelectorAll("a.dialog")];
  const message = row => row.pathname.startsWith("/messages/");
  if (!rows.some(message) || !rows.some(row => !message(row))) return;
  const group = document.createElement("div");
  group.className = "activity-filters";
  group.setAttribute("role","group");
  group.setAttribute("aria-label",uk ? "Види сповіщень" : "Notification types");
  const filters = [
    [uk ? "Усі" : "All", () => true],
    [uk ? "Активність" : "Activity", row => !message(row)],
    [uk ? "Чати" : "Chats", message]
  ];
  for (const [name, test] of filters) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name;
    button.setAttribute("aria-pressed", String(!group.childElementCount));
    button.addEventListener("click", () => {
      for (const peer of group.children) peer.setAttribute("aria-pressed",String(button === peer));
      for (const row of rows) row.hidden = !test(row);
    });
    group.append(button);
  }
  list.before(group);
})();
