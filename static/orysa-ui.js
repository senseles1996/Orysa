/* Keep full-screen activities and the four primary tabs in their own layouts. */
(() => {
  const root = document.body;
  const main = document.querySelector("main.container");
  const nav = document.querySelector("header.topbar > .nav");
  if (!main || !nav || root.matches(".broadcast,.watch-page,.call-page,.world-profile,.direct-chat,.group-chat") ||
      document.querySelector('meta[name="orysa-world"]')) return;
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]');
  if (!profile) return;
  // The existing authenticated poll also announces newly deployed builds.
  // Refresh untouched landing pages only. Once a person starts interacting,
  // leave navigation to them, including on a later return from the background.
  if (["/", "/messages", "/people", "/settings", "/search"].includes(location.pathname)) {
    const build = document.querySelector('meta[name="orysa-version"]')?.content;
    const number = version => /^1\.1\.\d+$/.test(version) ? Number(version.slice(4)) : 0;
    const watch = new AbortController();
    const stop = () => watch.abort();
    for (const type of ["pointerdown", "keydown", "input", "change", "submit", "scroll", "pagehide"]) {
      window.addEventListener(type, stop, {signal:watch.signal, capture:true, passive:true});
    }
    window.addEventListener("orysa:counts", ({detail}) => {
      if (!number(build) || number(detail.version) <= number(build) || document.hidden ||
          location.hash || location.search || scrollY || detail.incoming?.length ||
          document.querySelector("dialog[open],details[open],.incoming-call,[aria-busy=true],#form-error") ||
          document.activeElement !== document.body ||
          [...document.querySelectorAll("audio,video")].some(el => !el.paused || el.srcObject)) return;
      // A mixed-version rollout or cached response must not cause a reload loop.
      try {
        if (sessionStorage.getItem("orysa-refreshed-build") === detail.version) return;
        sessionStorage.setItem("orysa-refreshed-build", detail.version);
      } catch { return; }
      stop();
      location.reload();
    }, {signal:watch.signal});
  }

  const uk = document.documentElement.lang === "uk";
  const label = (ua,en) => uk ? ua : en;
  const create = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const lines = {
    grid:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    people:"M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Zm4-4a4 4 0 0 1 0 8m2 4c3 1 4 3 4 6",
    groups:"M3 3h14v12H9l-5 4v-4H3ZM21 8v12h-2v2l-5-3h-3",
    trend:"M2 17 9 10l4 4 8-9m-7 0h7v7",
    shop:"M4 8h16l1 13H3L4 8ZM8 10V7a4 4 0 0 1 8 0v3",
    hang:"M9 6a3 3 0 1 1 4 3l-1 1v2l9 5a1.5 1.5 0 0 1-1 3H4a1.5 1.5 0 0 1-1-3l9-5",
    bookmark:"M6 3h12v18l-6-4-6 4Z",
    chat:"M4 3h16v14H9l-5 4Zm5 5h6m-6 4h3",
    settings:"M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0Zm8 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z",
    close:"m6 6 12 12M18 6 6 18",
    arrow:"m9 6 6 6-6 6"
  };
  function icon(key) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    const p = document.createElementNS(ns,"path");
    p.setAttribute("d",lines[key]);
    svg.append(p);
    return svg;
  }
  const links = [
    ["/people","people",label("Люди","People")],
    ["/groups","groups",label("Спільноти","Communities")],
    ["/trending","trend",label("Тренди","Trending")],
    ["/shop","shop",label("Магазин","Shop")],
    [profile.pathname + "#wardrobe","hang",label("Гардероб","Wardrobe")],
    ["/saved","bookmark",label("Збережені дописи","Saved posts")],
    ["/messages/saved/all","chat",label("Збережені повідомлення","Saved messages")],
    ["/settings","settings",label("Налаштування","Settings")]
  ];
  const title = label("Розділи Orysa","Explore Orysa");
  function directory() {
    const list = create("div","ui-links");
    for (const [url,key,text] of links) {
      const a = create("a","ui-route");
      a.href = url;
      if (url === location.pathname) a.setAttribute("aria-current","page");
      a.append(icon(key), create("span","",text));
      list.append(a);
    }
    return list;
  }
  const dlg = create("dialog","ui-dialog");
  dlg.setAttribute("aria-label",title);
  const head = create("div","ui-dialog-head");
  const close = create("button","ui-menu");
  close.type = "button";
  close.setAttribute("aria-label",label("Закрити","Close"));
  close.append(icon("close"));
  head.append(create("h2","",title),close);
  const search = create("input","ui-filter");
  search.type = "search";
  search.autocomplete = "off";
  search.placeholder = label("Знайти розділ","Find a section");
  search.setAttribute("aria-label",search.placeholder);
  const none = create("p","muted",label("Нічого не знайдено","No matches"));
  none.setAttribute("role","status");
  const list = directory();
  function filter() {
    const query = search.value.toLocaleLowerCase().trim();
    for (const link of list.children) link.hidden = !link.textContent.toLocaleLowerCase().includes(query);
    none.hidden = !!list.querySelector("a:not([hidden])");
  }
  search.oninput = filter;
  dlg.addEventListener("keydown", e => {
    if (e.isComposing || e.altKey || e.metaKey || e.ctrlKey) return;
    const matches = Array.from(list.querySelectorAll("a:not([hidden])"));
    if (e.key === "Enter" && e.target === search) matches[0]?.click();
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const items = [search,...matches];
    const index = items.indexOf(e.target);
    const delta = e.key === "ArrowDown" ? 1 : -1;
    items[(Math.max(0,index) + delta + items.length) % items.length].focus();
  });
  dlg.append(head,search,list,none);
  function show() {
    if (document.querySelector("dialog[open]")) return;
    root.append(dlg);
    search.value = "";
    filter();
    dlg.showModal();
    search.focus();
  }
  close.onclick = () => dlg.close();
  dlg.addEventListener("close", () => {
    if (dlg.open) return; // A keyboard shortcut can reopen it before close fires.
    dlg.remove();
  });
  dlg.addEventListener("click",e=>{if(e.target === dlg) dlg.close();});
  document.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.code === "KeyK" && !e.defaultPrevented &&
        !e.target.isContentEditable && !e.target.closest("input,textarea,select")) {
      e.preventDefault();
      show();
    }
  });
})();
