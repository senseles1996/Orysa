/* Keep native GET forms, the original suggestion keyboard model and the
   server's visibility filters. Enhance only search and people listings. */
(() => {
  const form = document.querySelector('main > form.search-form:is([action="/search"],[action="/people"])');
  if (!form) return;
  const main = form.parentElement;
  const field = form.elements.namedItem("q");
  const submit = form.querySelector('button[type="submit"]');
  const uk = document.documentElement.lang === "uk";
  const people = form.getAttribute("action") === "/people";
  main.classList.add("find-view", people ? "find-people" : "find-all");
  const label = document.createElement("span");
  label.className = "visually-hidden";
  label.textContent = submit.textContent;
  submit.replaceChildren(label);
  submit.title = label.textContent;
  const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  icon.setAttribute("viewBox", "0 0 24 24");
  icon.setAttribute("aria-hidden", "true");
  icon.innerHTML = '<circle cx="10.5" cy="10.5" r="7"/><path d="M16 16l5 5"/>';
  submit.append(icon);
  if (people) {
    const heading = main.querySelector(".screen-head h1");
    const back = document.createElement("a");
    back.className = "find-back";
    back.href = "/search";
    back.setAttribute("aria-label", uk ? "До пошуку" : "Back to search");
    heading.before(back);
    if (document.documentElement.lang === "en") {
      field.placeholder = "Name or @username";
      field.setAttribute("aria-label", "Find people");
    }
    const empty = main.querySelector(".discover-grid .empty-state");
    if (empty) {
      const retry = document.createElement("a");
      retry.href = field.value ? "/people" : "/search";
      retry.textContent = field.value ? (uk ? "Усі люди" : "All people") : (uk ? "До пошуку" : "Back to search");
      empty.append(retry);
    }
    return;
  }
  const style = main.querySelector(".search-style");
  if (style) {
    const market = style.querySelector('a[href="/marketplace"]');
    const shop = style.querySelector('a[href="/shop/runway"]');
    if (market) market.textContent = uk ? "Речі від авторів" : "Creator items";
    if (shop) shop.textContent = uk ? "Магазин Orysa" : "Orysa shop";
  }
  const matches = main.querySelector(".search-matches");
  const tabs = main.querySelector(":scope > .feed-tabs");
  if (!matches) return;
  const initial = field.value.trim();
  // Results must never be mistaken for matches to an edited query. Give a
  // way to abandon editing without storing the user's searches in storage.
  const reset = document.createElement("a");
  reset.href = "/search";
  reset.className = "find-reset";
  reset.textContent = uk ? "До пошуку" : "Back to search";
  if (tabs) matches.after(reset);
  const sync = () => {
    const changed = field.value.trim() !== initial;
    main.classList.toggle("find-editing", changed || !matches.hidden);
    reset.hidden = !changed;
  };
  field.addEventListener("input", sync);
  window.addEventListener("pageshow", sync);
  new MutationObserver(sync).observe(matches, {attributes:true, attributeFilter:["hidden"]});
  sync();
})();

// The original starter art is local. While WebGL is warming up, show it
// only for an exact match, never for a modified face or body.
(() => {
  if (navigator.connection?.saveData || typeof starterPortraitKey !== "function") return;
  for (const canvas of document.querySelectorAll(".find-view canvas[data-avatar-poster]")) {
    if (canvas.classList.contains("poster-ready")) continue;
    let cfg;
    try { cfg = JSON.parse(canvas.dataset.avatarPoster); } catch { continue; }
    const key = cfg && starterPortraitKey(cfg);
    if (!key) continue;
    const photo = new Image();
    photo.onload = () => {
      if (canvas.classList.contains("poster-ready") || !canvas.isConnected) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.clearRect(0,0,canvas.width,canvas.height);
      ctx.drawImage(photo,0,0,canvas.width,canvas.height);
    };
    photo.src = versioned("/static/starter-" + key + ".webp");
  }
})();
