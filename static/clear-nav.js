(() => {
  const main = document.querySelector("main.container");
  if (!main) return;
  const uk = document.documentElement.lang === "uk";
  const path = location.pathname;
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
      try { history.replaceState({...history.state, activityFilter:index}, ""); } catch {}
    });
    group.append(button);
  }
  const previousFilter = history.state?.activityFilter;
  selectFilter(Number.isInteger(previousFilter) && filters[previousFilter] ? previousFilter : 0);
  list.before(group);
})();

// A route into a specific look. Keep checkout and the heavy 3D viewer on the runway.
(() => {
  const main = document.querySelector("main.container");
  if (!main) return;
  const home = main.querySelector(":scope > form.hero + .home-links");
  const search = main.querySelector(":scope > .search-explore");
  const auth = main.querySelector(':scope > .auth-card:has(form[action^="/login"],form[action^="/register"])');
  if (!home && !search && !auth) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const section = document.createElement("section");
  section.className = "collection-preview";
  section.setAttribute("aria-label", t("Колекція SS27","SS27 collection"));
  const names = ["Never Basic", "After Hours", "Raw Edge", "City Drift", "Soft Focus", "Off Grid"];
  const arrow = '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg>';
  section.innerHTML = `
    <div class="collection-frame">
      <div class="collection-copy">
        <span class="season">SS27 <i></i> ORYSA</span>
        <h2 dir="ltr"></h2>
        <span class="collection-count" aria-live="polite" aria-atomic="true"></span>
        <a class="open-look">${t("На подіум","View look")}${arrow}</a>
      </div>
      <a class="collection-model" tabindex="-1" aria-hidden="true" draggable="false">
        <img alt="" draggable="false"><img alt="" draggable="false"><img alt="" draggable="false">
      </a>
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
    current = (n + names.length) % names.length;
    const on = current + 1;
    section.querySelector("h2").textContent = names[current];
    copy.textContent = "0" + on + " / 06   " + t("3D-подіум","3D Runway");
    open.href = model.href = "/shop/runway?look=" + on;
    open.setAttribute("aria-label", t("Оглянути образ ","View look ") + names[current]);
    for (const [i,img] of [...model.children].entries()) {
      const index = (current + (i === 2 ? 0 : i ? 1 : -1) + names.length) % names.length;
      img.src = versioned("/static/runway-" + (index+1) + ".webp");
    }
    if (!changed) return;
    renderTile();
    try { history.replaceState({...history.state,[key]:current},""); } catch {}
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
      await subject.select(layer,current);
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
  const saved = history.state?.[key];
  select(Number.isInteger(saved) && saved>=0 && saved<names.length ? saved : auth ? 2 : 0,false);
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
  model.addEventListener("click", e => { if (suppress) e.preventDefault(); suppress = false; });
  if (auth) {
    main.classList.add("entry-screen");
    auth.after(section);
  } else if (search) {
    const links = document.createElement("div");
    links.className = "collection-links";
    links.innerHTML = `<a href="/shop">${t("Каталог","Catalogue")}${arrow}</a>
      <a href="/avatar?studio=1">${t("3D-студія","3D Studio")}${arrow}</a>
      <a href="/marketplace">${t("Маркетплейс","Marketplace")}${arrow}</a>`;
    section.append(links);
    search.after(section);
  } else {
    main.classList.add("runway-home");
    home.previousElementSibling.before(section);
    const top = document.createElement("nav");
    top.className = "collection-nav";
    top.ariaLabel = t("Магазин","Shop");
    top.innerHTML = `<a href="/search">${t("Пошук","Search")}</a>
      <a href="/shop">${t("Каталог","Catalogue")}</a>
      <a href="/avatar?studio=1">${t("3D-студія","3D Studio")}</a>`;
    document.querySelector(".topbar .logo")?.after(top);
  }
})();

// Keep the personal feed as the destination of the Home tab after sign-in.
(() => {
  const main=document.querySelector('main.container');
  if (!main || document.querySelector('meta[name="orysa-world"]')) return;
  const uk=document.documentElement.lang==='uk';
  const signed=!!document.querySelector('.bottom-nav a[href^="/profile/"]');
  function portal(container,hash='') {
    const a=document.createElement('a');
    a.href='/?world=sofia'+hash;
    a.className='story-portal';
    a.textContent=hash ? (uk?'Примірка Софії':'Sofia’s fitting') : (uk?'Світ Софії':'Sofia’s world');
    const arrow=document.createElement('span');
    arrow.textContent='↗';
    arrow.ariaHidden=true;
    a.append(arrow);
    container.before(a);
  }
  if (location.pathname==='/' && signed) {
    const logo=document.querySelector('header.topbar a.logo');
    if (logo) {
      logo.href='/?world=sofia';
      logo.title=uk?'Світ Софії':'Sofia’s world';
    }
  }
  if (location.pathname==='/search') {
    const preview=main.querySelector('.collection-preview');
    if (preview) portal(preview);
  }
  if(location.pathname==='/saved' && signed) portal(main.querySelector('h1')||main.firstElementChild,'#style');
})();
