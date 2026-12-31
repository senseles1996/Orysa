// Use an actual history entry when available; otherwise keep the matching
// same-origin list URL. Older Safari can restore filters without guessing history.
(() => {
  function previousDestination() {
    const nav = window.navigation;
    if (nav?.canGoBack && nav.currentEntry) {
      const entry = nav.entries()[nav.currentEntry.index - 1];
      if (entry?.url) return {url: new URL(entry.url), nav};
    }
    if (nav) return null;
    const referrer = window.OrysaNavigation?.referrer ?? document.referrer;
    if (!referrer) return null;
    try { return {url: new URL(referrer)}; } catch { return null; }
  }
  function returnTo(event, link, match, samePath = false) {
    if (event.defaultPrevented || event.button || event.altKey || event.ctrlKey ||
        event.shiftKey || event.metaKey || link.target || link.hasAttribute("download")) return;
    const previous = previousDestination();
    if (!previous || previous.url.origin !== location.origin ||
        (!samePath && previous.url.pathname === location.pathname) || !match(previous.url, !!previous.nav)) return;
    if (!previous.nav) {
      // Let the native link (or the portable radio router) handle navigation.
      // This is deliberately not history.back(): the referrer need not be the
      // preceding entry after a reload, redirect, or opening another tab.
      link.href = previous.url.href;
      return;
    }
    event.preventDefault();
    previous.nav.back().finished.catch(() => {
      if (document.visibilityState === "visible") location.assign(link.href);
    });
  }
(() => {
  const main = document.querySelector("main.container");
  if (!main) return;
  const uk = document.documentElement.lang === "uk";
  const path = location.pathname;
  // Keep horizontal navigation local to its row, without moving the page.
  if (["/search","/connections","/studio","/watch"].includes(path)) {
    // Search can replace the entire tab bar. Always measure the live rows.
    const reveal = () => {
      for (const row of main.querySelectorAll("nav.feed-tabs,nav.cx-tabs")) {
        row.classList.add("mobile-tab-row");
        const selected = row.querySelector('a[aria-current]:not([aria-current="false"]),a.selected');
        if (!selected || !row.clientWidth || row.scrollWidth <= row.clientWidth) continue;
        const r = row.getBoundingClientRect(), a = selected.getBoundingClientRect();
        const dx = a.left < r.left ? a.left-r.left-8 : a.right > r.right ? a.right-r.right+8 : 0;
        if (dx) row.scrollBy({left:dx,behavior:"instant"});
      }
    };
    reveal();
    document.fonts?.ready.then(reveal);
    window.addEventListener("pageshow", reveal);
    window.addEventListener("resize", reveal);
  }
  if (document.querySelector("nav.bottom-nav[data-guest]") &&
      ["/","/shop","/marketplace","/search","/login","/register"].includes(path)) {
    document.body.classList.add("public-shop");
  }
  if (/^\/(settings|notifications|groups|live|saved|wallet|looks|studio|drafts|trending|help|collections|missions|referrals)$/.test(path)) {
    main.classList.add("clear-detail");
  }
  // A secondary screen always has a safe fixed destination. Use browser Back
  // only for the matching entry so a filtered list keeps its scroll position.
  const back = document.querySelector("a.section-back");
  // Topics and their parent list share /threads. Only restore a list entry,
  // never another topic, a moderation action, or an arbitrary return URL.
  const listBack = main.querySelector("a.rt-back, a.help-return");
  listBack?.addEventListener("click", event => {
    const topic = path === "/threads" && new URLSearchParams(location.search).has("topic");
    returnTo(event, listBack, from => from.pathname === listBack.pathname &&
      (!topic || [...from.searchParams.keys()].every(key => ["region", "sort", "before"].includes(key))), topic);
  });
  // Keep the label of the destination on the single return control.
  const library=main.querySelector(".studio-library");
  if (library && back?.pathname==="/studio" && back.getClientRects().length) {
    back.classList.add("creator-return");
    const caption=uk?"Студія автора":"Creator studio";
    back.setAttribute("aria-label",caption);
    back.append(document.createTextNode(caption));
    library.remove();
  }
  // Keep the wordmark, without a second link to the same home screen.
  const logo=document.querySelector('header.topbar .logo[href="/"]');
  const home=document.querySelector('body > .bottom-nav a[href="/"]');
  if (logo) {
    const visible = link => link?.getClientRects().length && getComputedStyle(link).visibility === "visible";
    const syncLogo = () => {
      // Keep the same wordmark, but restore its desktop Home link when the dock hides.
      if ((back?.pathname === "/" && !back.search && !back.hash && visible(back)) || visible(home)) {
        logo.removeAttribute("href");
        logo.setAttribute("role","img");
      } else {
        logo.setAttribute("href","/");
        logo.removeAttribute("role");
      }
    };
    syncLogo();
    window.addEventListener("pageshow",syncLogo);
    window.addEventListener("resize",syncLogo);
  }
  // Hide only generic shortcuts while their exact destination is in the dock.
  // Preserve the keyboard/desktop fallback when the dock disappears.
  const shortcut = path === "/calls" ? '.personal-history > a[href="/messages"]'
    : path === "/messages/saved/all" ? '.saved-index > a[href="/messages"]'
    : path === "/saved" ? '.card.empty > a[href="/"]'
    : path.startsWith("/stories/") ? ':scope > p:last-child > a[href="/"]' : null;
  function syncShortcut() {
    const link = main.querySelector(shortcut);
    if (!link) return;
    const visible = [...document.querySelectorAll("nav.bottom-nav a[href]")].some(item =>
      item.href === link.href && item.getClientRects().length && getComputedStyle(item).visibility === "visible");
    // Keep an actual archive return (including its inbox filter/scroll) but
    // don't show a second generic Chats link when reached from elsewhere.
    const previous = path === "/messages/saved/all" && previousDestination()?.url;
    const contextual = previous && previous.origin === location.origin && previous.pathname === "/messages";
    link.classList.toggle("dock-redundant", visible && !contextual);
  }
  if (shortcut) {
    syncShortcut();
    document.addEventListener("DOMContentLoaded",syncShortcut);
    window.addEventListener("pageshow",syncShortcut);
    window.addEventListener("resize",syncShortcut);
  }
  if (path === "/looks" && back?.getClientRects().length) {
    const inline = main.querySelector('.muted a[href="/me?tab=wardrobe"]');
    if (inline && inline.href === back.href) {
      const label = uk ? "Гардероб" : "Wardrobe";
      back.classList.add("creator-return");
      back.setAttribute("aria-label",label);
      back.append(document.createTextNode(label));
      inline.replaceWith(inline.textContent);
    }
  }
  // A mission reward can change both the balance and the inventory.
  // Reopen a known screen with fresh data, never a user-supplied redirect.
  if (path === "/missions") {
    const hash = location.hash;
    const shop = /^#shop=([a-z0-9_]{1,48})(?:&look=([1-6]))?$/.exec(hash);
    const bag = /^#bag=([1-6])$/.exec(hash);
    const item = /^#piece=([a-z0-9_]{1,48})(?:&runway=([1-6]))?$/.exec(hash);
    const look = /^#outfit=([1-6])$/.exec(hash);
    if (shop || bag || item || look || hash === "#wardrobe") {
      const link = document.createElement("a");
      link.className = "mission-return btn btn-secondary";
      if (shop) {
        link.href = "/shop?piece="+shop[1]+(shop[2]?"&look="+shop[2]:"");
        link.textContent = uk ? "До речі в магазині" : "Back to item";
      } else if (bag) {
        link.href = "/shop/runway?look="+bag[1]+"#resume";
        link.textContent = uk ? "Повернутися до кошика" : "Back to bag";
      } else {
        link.href = "/me?tab=wardrobe"+(item?"&"+hash.slice(1):look?"&runway="+look[1]:"");
        link.textContent = uk ? "Повернутися до примірки" : "Back to fitting";
      }
      main.querySelector("h1")?.after(link);
      if (back && link.isConnected) back.remove();
      // Preserve the same fragment on a normal POST followed by a 303.
      for (const form of main.querySelectorAll('.mission form[action^="/missions/"]')) {
        form.action = new URL(form.action).pathname+hash;
      }
      return;
    }
  }
  function matchesParent(previous, hasHistory) {
      // A different explicit tab or anchor is not the requested destination.
      if (back.search && back.search !== previous.search) return false;
      if (back.hash && back.hash !== previous.hash) return false;
      if (previous.pathname === back.pathname) return true;
      if (!hasHistory || back.classList.contains("creator-return")) return false;
      const parents={
        "/video-editor":["/studio","/series","/profile","/"],
        "/studio":["/video-editor","/","/profile"],
        "/drafts":["/video-editor","/studio","/profile"],
        "/live":["/watch","/"],
        "/marketplace":["/shop","/search"],
        "/shop":["/marketplace","/search"],
        "/settings":["/notifications","/profile"],
        "/rules":["/trust"],
        "/pricing":["/trust","/wallet","/shop"],
        "/trust":["/rules","/pricing"],
        "/notifications":["/settings","/"]
      };
      const prior=/^\/profile\/[a-zA-Z0-9_]+$/.test(previous.pathname)?"/profile":previous.pathname;
      return parents[path]?.includes(prior);
  }
  back?.addEventListener("click", event => returnTo(event, back, matchesParent));
  // A real return preserves the list position. On a direct visit the dock
  // already offers the same destination, including its accessible label.
  if (path === "/people" || (back && !back.classList.contains("creator-return"))) {
    const syncParent = () => {
      // The people module creates its link after this script runs.
      const parentLink = path === "/people" ? main.querySelector('.screen-head > a[href="/search"]') : back;
      if (!parentLink) return;
      const previous = previousDestination();
      const contextual = previous && previous.url.origin === location.origin &&
        previous.url.pathname !== path && (parentLink === back
          ? matchesParent(previous.url, !!previous.nav)
          : previous.url.pathname === parentLink.pathname);
      const duplicate = !contextual && [...document.querySelectorAll("nav.bottom-nav a[href]")].some(item =>
        item.href === parentLink.href && item.getClientRects().length && getComputedStyle(item).visibility === "visible");
      parentLink.classList.toggle("dock-redundant", duplicate);
    };
    syncParent();
    document.addEventListener("DOMContentLoaded", syncParent);
    window.addEventListener("pageshow", syncParent);
    window.addEventListener("resize", syncParent);
  }
  if (path === "/groups") {
    const panel = main.querySelector("#new-community");
    if (panel && location.hash === "#new-community") panel.open = true;
  }
  if (path !== "/notifications") return;
  const list = main.querySelector(".activity-list");
  if (!list) return;
  const rows = [...list.querySelectorAll("a.dialog")];
  const message = row => row.pathname.startsWith("/messages/");
  if (!rows.length) return;
  const mixed = rows.some(message) && rows.some(row => !message(row));
  const group = document.createElement("div");
  group.className = "activity-filters";
  group.setAttribute("role","group");
  group.setAttribute("aria-label",uk ? "Види сповіщень" : "Notification types");
  const filters = [
    [uk ? "Усі" : "All", () => true],
    [uk ? "Активність" : "Activity", row => !message(row)],
    [uk ? "Чати" : "Chats", message]
  ];
  function selectFilter(index) {
    const test = filters[index][1];
    for (const peer of group.children) peer.setAttribute("aria-pressed",String(group.children[index] === peer));
    for (const row of rows) row.hidden = !test(row);
  }
  for (const [index, [name]] of filters.entries()) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name;
    button.addEventListener("click", () => {
      selectFilter(index);
      const {activityReturn, ...state} = history.state || {};
      try { history.replaceState({...state, activityFilter:index}, ""); } catch {}
    });
    group.append(button);
  }
  const previousFilter = history.state?.activityFilter;
  selectFilter(mixed && Number.isInteger(previousFilter) && filters[previousFilter] ? previousFilter : 0);
  if (mixed) list.before(group);
  // Store only the server-provided stable key and layout offset, not the
  // contents of an alert. This handles cold Back and the portable radio router.
  list.addEventListener("click", event => {
    if (event.defaultPrevented || event.button || event.metaKey ||
        event.ctrlKey || event.altKey || event.shiftKey) return;
    const row = event.target.closest("a.dialog[data-notice-key]");
    if (!row || row.target || row.hasAttribute("download")) return;
    const activityReturn = {key:row.dataset.noticeKey, top:row.getBoundingClientRect().top};
    try { history.replaceState({...history.state,activityReturn}, ""); } catch {}
  });
  function restoreNotice() {
    const saved = history.state?.activityReturn;
    if (!saved || !Number.isFinite(saved.top)) return;
    requestAnimationFrame(() => {
      const row = rows.find(r => !r.hidden && r.dataset.noticeKey === saved.key);
      if (!row || !row.isConnected || !row.getClientRects().length) return;
      if (document.activeElement !== document.body && document.activeElement !== row) return;
      const offset = row.getBoundingClientRect().top - saved.top;
      if (Math.abs(offset) > 1) scrollBy({top:offset, behavior:"instant"});
      row.focus({preventScroll:true});
    });
  }
  window.addEventListener("pageshow",restoreNotice);
})();

// A route into a specific look. Keep checkout and the heavy 3D viewer on the runway.
(() => {
  const main = document.querySelector("main.container");
  if (!main) return;
  const search = main.querySelector(":scope > .search-explore");
  if (!search || new URLSearchParams(location.search).get('q')?.trim()) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const section = document.createElement("section");
  section.className = "collection-preview";
  section.setAttribute("aria-label", t("Колекція SS27","SS27 collection"));
  // SS27 links point to collections, the posters and WebGL viewer to actors.
  const names = ["Never Basic", "After Hours", "Raw Edge", "City Drift", "Soft Focus", "Off Grid"];
  const entries = Object.entries(studioRunwayCast).map(([look,model])=>({
    look:Number(look), model, name:names[look-1]
  }));
  const arrow = '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>';
  section.innerHTML = `
    <div class="collection-frame">
      <div class="collection-copy">
        <span class="season">SS27 <i></i> ORYSA</span>
        <h2 dir="ltr"></h2>
        <span class="collection-count" aria-live="polite" aria-atomic="true"></span>
        <a class="open-look">${t("На подіум","View look")}${arrow}</a>
      </div>
      <div class="collection-model" aria-hidden="true" draggable="false">
        <img alt="" draggable="false"><img alt="" draggable="false"><img alt="" draggable="false">
      </div>
      <div class="collection-controls">
        <button type="button" aria-label="${t('Попередній образ','Previous look')}">${arrow}</button>
        <button type="button" aria-label="${t('Наступний образ','Next look')}">${arrow}</button>
      </div>
    </div>`;
  const copy = section.querySelector(".collection-count");
  const model = section.querySelector(".collection-model");
  const open = section.querySelector(".open-look");
  const controls = section.querySelectorAll("button");
  const key = "orysaCollection";
  const rtl = document.documentElement.dir === "rtl";
  let current = 0;
  function select(n, changed = true) {
    current = (n + entries.length) % entries.length;
    const {name,look} = entries[current];
    section.querySelector("h2").textContent = name;
    copy.textContent = "0" + (current+1) + " / 0" + entries.length + "   " + t("3D-подіум","3D Runway");
    open.href = "/shop/runway?look=" + look;
    open.setAttribute("aria-label", t("Оглянути образ ","View look ") + name);
    for (const [i,img] of [...model.children].entries()) {
      const index = (current + (i === 2 ? 0 : i ? 1 : -1) + entries.length) % entries.length;
      img.src = versioned("/static/portrait-" + entries[index].model + ".webp");
    }
    if (!changed) return;
    renderTile();
    try { history.replaceState({...history.state,[key]:look-1},""); } catch {}
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      model.lastElementChild.animate([{opacity:.52,transform:"translateX(9px)"},{opacity:1,transform:"none"}],{duration:215});
    }
  }
  // Lazy 3D on visible collection tiles. Preserve the image as fallback and keep
  // pointer handling on the original link so swipe and navigation still work.
  const motion=matchMedia('(prefers-reduced-motion:reduce)');
  const poster=model.lastElementChild;
  const layer=document.createElement('span');
  layer.className='collection-actor';
  layer.ariaHidden=true;
  model.after(layer);
  let subject, seen=false, sequence=0;
  function place() {
    const height=Math.min(poster.clientHeight, poster.clientWidth*3);
    layer.style.cssText='height:'+height+'px;left:'+
      (model.offsetLeft+poster.offsetLeft+poster.clientWidth*.5)+'px;top:'+
      (model.offsetTop+poster.offsetTop+poster.clientHeight*.5)+'px';
  }
  new ResizeObserver(place).observe(poster);
  async function renderTile() {
    const token=++sequence;
    if(!seen || motion.matches || navigator.connection?.saveData) {
      subject?.suspend(true);
      return;
    }
    try {
      const api=await import(versioned('/static/runway-3d.js'));
      if(token!==sequence) return;
      subject ||= api.viewer(assetV,{preview:true});
      subject.suspend(false);
      place();
      await subject.select(layer,entries[current].model-1);
    } catch {
      if (token===sequence) {subject?.dispose();subject=null;layer.classList.remove('live');}
    }
  }
  new IntersectionObserver(([item])=>{
    seen=item.isIntersecting;
    renderTile();
  },{threshold:0}).observe(model);
  motion.addEventListener('change',renderTile);
  model.addEventListener('pointermove',e=>{
    const r=model.getBoundingClientRect();
    subject?.gaze((e.clientX-r.left)*2/r.width-1);
  });
  // Preserve earlier history entries, stored as zero-based collection IDs.
  const saved = entries.findIndex(entry=>entry.look-1===history.state?.[key]);
  select(saved>=0 ? saved : 0,false);
  controls[0].onclick = () => select(current-1);
  controls[1].onclick = () => select(current+1);
  section.addEventListener("keydown", e => {
    if (e.altKey || e.ctrlKey || e.metaKey || !["ArrowLeft","ArrowRight"].includes(e.key)) return;
    e.preventDefault();
    select(current + ((e.key === "ArrowRight") !== rtl ? 1 : -1));
  });
  let start, suppress = false;
  model.addEventListener("pointerdown", e => {
    if (e.button || !e.isPrimary) return;
    suppress = false;
    start = {x:e.clientX,y:e.clientY,id:e.pointerId};
    model.setPointerCapture(e.pointerId);
  });
  model.addEventListener("pointercancel", () => { start = null; });
  model.addEventListener("pointerup", e => {
    if (start?.id !== e.pointerId) return;
    const dx = e.clientX - start.x, dy = e.clientY - start.y;
    start = null;
    if (Math.abs(dx) < 28 || Math.abs(dx)<Math.abs(dy)) return;
    suppress = true;
    select(current + ((dx < 0) !== rtl ? 1 : -1));
  });
  model.addEventListener("click", e => {
    if (!suppress && !e.defaultPrevented) open.click();
    suppress = false;
  });
  search.after(section);
})();

// Reuse the previous same-origin list when it is the actual parent of
// a conversation or archive. A fresh link still has its ordinary href.
document.addEventListener("click", event => {
  const link = event.target.closest?.('a.chat-back[href="/messages"],.saved-index > a[href="/messages"],a.watch-exit[href="/?feed=all"],.screen-head > a[href="/search"]');
  if (!link) return;
  returnTo(event, link, from => {
    if (from.pathname !== link.pathname) return false;
    return !link.matches(".watch-exit") ||
      (!from.hash && [...from.searchParams.keys()].every(key => ["feed","page"].includes(key)));
  });
}, true);
})();
