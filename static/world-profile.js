// Enhance only full profiles. The server has already checked each post's visibility.
(() => {
  const root = document.getElementById("world-room");
  const tools = document.getElementById("loft-tools")?.content;
  if (!root || !tools) return;
  const uk = document.documentElement.lang === "uk";
  const label = (ua, en) => uk ? ua : en;
  const main = root.closest("main");
  const stage = root.querySelector(".world-room");
  const owner = Boolean(root.querySelector(".loft-closet"));
  const get = selector => tools.querySelector(selector);
  const make = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const actions = get(".loft-actions");
  const filters = get(".loft-filters");
  const back = get("[data-loft-back]");
  const coverButton = get("[data-cover-select]");
  const edit = get("[data-edit-profile]");
  const bar = get(".loft-top");
  const heading = make("h2", "loft-title", root.dataset.worldTitle);
  const meta = root.querySelector(".profile-meta");
  const stats = meta.querySelector(".profile-stats");
  const name = meta.querySelector("h1");
  const handle = Array.from(meta.querySelectorAll(".muted")).find(p => p.textContent.trim().startsWith("@"));
  if (handle) handle.textContent = handle.textContent.trim().split(" · ")[0];
  const photo = root.querySelector(".loft-cover");
  const articleIDs = new Set(root.dataset.coverOptions.split(" ").filter(Boolean));
  const nav = document.querySelector(".topbar .nav");
  const roomLink = actions.querySelector('[href="#world-room"]');
  const customize = root.querySelector(".world-customize");
  const account = main.querySelector(".profile-options:has(.more-grid)");
  const editor = main.querySelector(".profile-edit");
  const hero = make("div", "loft-hero");
  if (photo) {
    hero.append(photo);
    hero.classList.add("has-image");
    const fail = () => {
      hero.classList.remove("has-image");
      photo.remove();
    };
    photo.addEventListener("error", fail);
    if (photo.complete && !photo.naturalWidth) fail();
  }
  root.prepend(hero);
  const originalActions = root.querySelector(".profile-actions");
  root.insertBefore(stats, originalActions);
  stats.after(actions);
  const status = make("p", "loft-status");
  status.setAttribute("role", "status");
  root.append(status);
  let timer;
  function announce(message) {
    clearTimeout(timer);
    status.textContent = message;
    timer = setTimeout(() => { status.textContent = ""; }, 3500);
  }
  if (customize) {
    const parent = customize.parentElement;
    customize.title = customize.getAttribute("aria-label") || customize.textContent;
    stage.append(customize);
    parent.remove();
    actions.classList.add("profile-editors");
  }
  hero.append(stage, meta, heading);
  bar.append(back);
  nav.before(bar);
  const goToDetails = panel => {
    panel.open = true;
    panel.querySelector("summary").focus({preventScroll:true});
    panel.scrollIntoView({block:"start"});
  };
  // Keep one control per action. Move the original sections and forms so
  // permission checks, confirmations and keyboard operation stay intact.
  if (editor) {
    const wrap = make("div", "loft-owner");
    actions.before(wrap);
    wrap.append(actions, editor);
    const toggle = editor.querySelector("summary");
    toggle.dataset.editProfile = "";
    toggle.title = edit.getAttribute("aria-label");
    toggle.setAttribute("aria-label", toggle.title);
    toggle.replaceChildren(...edit.childNodes);
    if (articleIDs.size) toggle.after(coverButton);
    editor.addEventListener("toggle", () => {
      if (editor.open) editor.scrollIntoView({block:"nearest"});
    });
    editor.addEventListener("keydown", event => {
      if (event.key === "Escape" && editor.open && !document.querySelector("dialog[open]")) {
        editor.open = false;
        toggle.focus();
      }
    });
  }
  const block = originalActions.querySelector("#block");
  const report = originalActions.querySelector(".post-menu");
  const menuIcon = bar.querySelector("[data-menu-icon]");
  const menu = account || make("details", "profile-options");
  if (account || block || report) {
    const toggle = account?.querySelector("summary") || make("summary");
    const panel = account?.querySelector("section") || make("section");
    menu.classList.add("loft-menu");
    panel.className = "loft-panel";
    toggle.title = owner ? label("Обліковий запис", "Account") : label("Дії профілю", "Profile actions");
    toggle.setAttribute("aria-label", toggle.title);
    toggle.replaceChildren(...menuIcon.childNodes);
    if (account) {
      toggle.dataset.account = "";
      const list = panel.querySelector(".more-grid");
      list.setAttribute("aria-label", toggle.title);
      // The gallery already links to saved posts.
      if (filters.querySelector('a[href="/saved"]')) list.querySelector('a[href="/saved"]')?.remove();
    } else {
      toggle.dataset.loftMore = "";
      if (report) panel.append(report);
      if (block) panel.append(block);
      menu.append(toggle, panel);
    }
    menuIcon.replaceWith(menu);
    document.addEventListener("click", event => {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
    document.addEventListener("keydown", event => {
      if (menu.open && event.key === "Escape" && !document.querySelector("dialog[open]")) {
        menu.open = false;
        toggle.focus();
      }
    });
    document.addEventListener("focusin", event => {
      if (menu.open && !menu.contains(event.target) && !document.querySelector("dialog[open]")) menu.open = false;
    });
  } else menuIcon.remove();
  if (!owner) {
    originalActions.classList.add("loft-visitor");
    roomLink.setAttribute("aria-label", root.dataset.worldTitle);
    roomLink.title = root.dataset.worldTitle;
    roomLink.lastChild.textContent = label("Світ", "World");
    originalActions.append(roomLink);
    actions.remove();
  }
  for (const item of filters.children) {
    const text = item.getAttribute("aria-label");
    item.title = text;
    item.append(make("span", "", text));
  }
  bar.querySelector("[data-share-profile]").addEventListener("click", async () => {
    const url = location.origin + location.pathname + (inside() ? "#world-room" : "");
    try {
      if (navigator.share) await navigator.share({title:name.textContent.trim(), url});
      else {
        await navigator.clipboard.writeText(url);
        announce(label("Посилання скопійовано", "Link copied"));
      }
    } catch (error) {
      if (error.name !== "AbortError") window.prompt(label("Посилання на профіль", "Profile link"), url);
    }
  });
  // Preserve the actual post DOM, including moderated text, video and controls.
  const cards = Array.from(main.querySelectorAll("#world-posts ~ article.post"));
  const shelf = make("section", "loft-album");
  shelf.id = "gallery";
  const grid = make("div", "loft-grid");
  const empty = make("p", "loft-empty");
  empty.setAttribute("role", "status");
  shelf.append(filters, grid, empty);
  root.after(shelf);
  const total = stats.firstElementChild;
  const jump = make("a", "loft-count");
  jump.href = "#gallery";
  jump.append(...total.childNodes);
  total.replaceWith(jump);
  const dialog = make("dialog", "loft-dialog");
  const close = make("button", "loft-close", label("Закрити", "Close"));
  close.type = "button";
  close.addEventListener("click", () => dialog.close());
  dialog.setAttribute("aria-label", label("Допис","Post"));
  dialog.append(close);
  main.append(dialog);
  const options = make("dialog", "loft-dialog");
  const cancel = close.cloneNode(true);
  cancel.addEventListener("click", () => options.close());
  const choices = make("div", "loft-grid");
  const errors = make("p", "loft-errors");
  errors.setAttribute("role","status");
  const pick = label("Закріпити фото як обкладинку", "Pin a photo as your cover");
  options.setAttribute("aria-label", pick);
  options.append(cancel, make("h2", "", pick), make("p", "", label(
    "Фото замінить закріплений допис. Видимість залишиться такою, як у дописі.",
    "This replaces the pinned post and keeps the original audience.")), choices, errors);
  if (owner && articleIDs.size) main.append(options);
  coverButton.addEventListener("click", () => options.showModal());
  let saving = false;
  function addChoice(id, image) {
    const current = id === root.dataset.coverId;
    const button = make("button", "loft-tile");
    button.type = "button";
    button.setAttribute("aria-label", current ? label("Зняти обкладинку", "Remove cover") :
      pick + " · " + (image.alt || id));
    button.append(image.cloneNode());
    if (current) button.append(make("span", "loft-remove", label("Зняти", "Remove")));
    button.addEventListener("click", async () => {
      if (saving) return;
      saving = true;
      errors.textContent = label("Зберігаємо…","Saving…");
      try {
        await postJson("/posts/" + id + "/pin", {});
        location.replace(location.pathname);
      } catch (err) {
        errors.textContent = err.message;
        if (err.rejected) saving = false;
        else errors.textContent = label("Оновіть сторінку, щоб перевірити результат.", "Refresh to check the result.");
      }
    });
    choices.append(button);
  }
  for (const card of cards) {
    const id = card.id.slice(5);
    const media = card.querySelector("img.post-image, video.post-video");
    const video = media?.tagName === "VIDEO";
    const tile = make("button", "loft-tile");
    tile.type = "button";
    tile.dataset.kind = video ? "video" : "post";
    const words = card.querySelector(".post-body")?.textContent.trim() || "";
    tile.setAttribute("aria-label", (video ? label("Відео", "Video") : label("Допис", "Post")) +
      " · " + (words || media?.alt || id).slice(0,100));
    if (media && !video) {
      const image = new Image();
      image.loading = "lazy";
      image.alt = media.alt;
      image.src = media.src;
      tile.append(image);
      if (articleIDs.has(id)) addChoice(id, image);
    } else if (video) {
      const poster = media.getAttribute("poster");
      if (poster) {
        const image = new Image();
        image.loading = "lazy";
        image.alt = "";
        image.src = poster;
        tile.append(image);
      } else {
        // Use an offscreen decoder for a single frame, never autoplay a grid of videos.
        if (words) tile.append(make("span", "loft-excerpt", words.slice(0,66)));
        const frame = document.createElement("video");
        frame.setAttribute("aria-hidden","true");
        frame.muted = frame.playsInline = true;
        frame.preload = "none";
        frame.src = media.src;
        tile.append(frame);
        bindVideoCover(frame, Number(media.dataset.coverAt || media.dataset.trimStart) || .001);
      }
      tile.append(filters.querySelector('[data-kind="video"] svg').cloneNode(true));
    } else {
      tile.append(make("span", "loft-excerpt", words.slice(0,90) || label("Допис","Post")));
    }
    const gift = card.querySelector('.post-actions a[href$="#gifts"]');
    if (gift && gift.pathname === location.pathname) {
      const panel = main.querySelector("#gifts");
      if (!panel?.querySelector('form[action$="/gift"]')) gift.remove();
      else gift.addEventListener("click", event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        dialog.close();
        if (location.hash !== "#gifts") location.hash = "gifts";
        goToDetails(panel);
      });
    }
    card.hidden = true;
    dialog.append(card);
    tile.addEventListener("click", () => {
      card.hidden = false;
      dialog.showModal();
      dialog.scrollTop = 0;
    });
    grid.append(tile);
  }
  dialog.addEventListener("close", () => {
    dialog.querySelectorAll("video, audio").forEach(media => media.pause());
    cards.forEach(card => {card.hidden = true;});
  });
  const select = kind => {
    filters.querySelectorAll("button").forEach(button =>
      button.setAttribute("aria-pressed", String(button.dataset.kind === kind)));
    for (const tile of grid.children) tile.hidden = kind !== "all" && tile.dataset.kind !== kind;
    empty.textContent = grid.querySelector("button:not([hidden])") ? "" : kind === "video"
      ? label("Відео ще немає", "No videos yet") : label("Дописів ще немає", "No posts yet");
  };
  filters.querySelectorAll("button").forEach(button => button.addEventListener("click", () => select(button.dataset.kind)));
  select("all");
  main.querySelector("#world-posts + .empty")?.remove();
  main.querySelector("#world-posts")?.remove();
  function inside() { return location.hash === "#world-room"; }
  // Only traverse entries created by our own controls. A shared link may
  // have an unrelated site, or no page at all, behind it.
  let returning = false;
  const ownStep = step => step?.hash === location.hash && step.page === performance.timeOrigin;
  function changePanel(hash, push) {
    const oldURL = location.href;
    const {loftStep, ...state} = history.state || {};
    if (push) {
      const from = location.hash;
      state.loftStep = {from, hash, page:performance.timeOrigin,
        viaRoom:inside() && ownStep(loftStep) && loftStep.from === ""};
      history.pushState(state, "", hash);
    } else {
      history.replaceState(state, "", location.pathname + location.search + hash);
    }
    window.dispatchEvent(new HashChangeEvent("hashchange", {oldURL, newURL:location.href}));
  }
  root.openLoftPanel = hash => {
    if (returning || location.hash === hash) return;
    try { changePanel(hash, true); }
    catch { location.hash = hash; }
  };
  root.closeLoftPanel = hash => {
    if (returning) return;
    const step = history.state?.loftStep;
    if (ownStep(step) && (step.from === hash || (!hash && step.viaRoom))) {
      returning = true;
      history.go(step.from === hash ? -1 : -2);
    } else changePanel(hash, false);
  };
  // Keep modified clicks and opening in a new tab native.
  main.addEventListener("click", event => {
    if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
        event.altKey || event.shiftKey) return;
    const link = event.target.closest('a.loft-wardrobe, a.loft-room-closet, a.pm-garments, a[href="#world-room"]');
    if (!link || link.target || link.hasAttribute("download")) return;
    if (!["#wardrobe","#world-room"].includes(link.getAttribute("href"))) return;
    event.preventDefault();
    root.openLoftPanel(link.hash);
  });
  // Keep the avatar, camera and clothing in place. Only the scenery moves.
  const shade = make("div", "loft-depth");
  shade.setAttribute("aria-hidden", "true");
  hero.append(shade);
  let previousRoom, motion = [];
  // One visit can preview a room, without editing the saved outfit.
  // Consume the deep link once, so Back after a save cannot replay it.
  const entry = new URL(location.href);
  const requested = entry.searchParams.get('room');
  if (owner && inside() && ['penthouse','riviera'].includes(requested)) {
    if (stage.dataset.scene !== requested) stage.dataset.preview = requested;
    entry.searchParams.delete('room');
    history.replaceState(history.state, '', entry);
  }
  // Only the owner's penthouse has a private, per-device arrangement.
  let furniture, companion;
  function arrange() {
    if (owner && inside() && !furniture && (stage.dataset.preview || stage.dataset.scene) === 'penthouse') {
      furniture = import(versioned('/static/penthouse.js')).then(module =>
        module.install(root, hero, stage, label)).catch(() => { furniture = null; });
    }
  }
  if (owner) new MutationObserver(arrange).observe(stage, {attributes:true,attributeFilter:['data-scene','data-preview']});
  let aura;
  function showInterior() {
    if (!owner || aura) return;
    // The profile and wardrobe do not need the room assets.
    aura = import(versioned("/static/aura-room.js")).then(module =>
      module.interior(root, hero, versioned, label)).catch(() => { aura = null; });
  }
  function route() {
    returning = false;
    const open = inside();
    if (!open && !/^#(?:piece=|wardrobe|outfit=)/.test(location.hash)) delete stage.dataset.preview;
    const changing = previousRoom !== undefined && previousRoom !== open;
    // The actor's own transform belongs to the camera. Match the outer
    // plane at the shoulders so a change in stage height never stretches it.
    const plane = changing && (document.querySelector(".wc-studio-host .pm-plane") ||
      hero.querySelector(".pm-plane"));
    const before = plane && plane.getBoundingClientRect();
    document.body.classList.toggle("in-loft", open);
    if (changing) {
      motion.forEach(animation => animation.cancel());
      motion = [];
      if (shade.animate && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const options = {duration:open ? 420 : 300, easing:"cubic-bezier(.23,.74,.26,1)"};
        if (before?.height && plane.animate) {
          requestAnimationFrame(() => {
            if (previousRoom !== open || !hero.contains(plane)) return;
            const after = plane.getBoundingClientRect();
            if (!after.height) return;
            const x = before.left - after.left + (before.width - after.width) / 2;
            const y = before.top - after.top + (before.height - after.height) * .18;
            const scale = Math.max(.65, Math.min(1.5, before.height / after.height));
            motion.push(plane.animate([
              {transformOrigin:"50% 18%", transform:`translate(${x}px,${y}px) scale(${scale})`},
              {transformOrigin:"50% 18%", transform:"none"}
            ], options));
          });
        }
        const scenery = hero.querySelector(".pm-land") || (!open && photo);
        if (scenery && scenery.animate) motion.push(scenery.animate([
          {transform:open ? "scale(1)" : "scale(1.085)"},
          {transform:open ? "scale(1.055)" : "scale(1.015)", offset:.48},
          {transform:"scale(1)"}
        ], options));
        motion.push(shade.animate([{opacity:0},{opacity:.68,offset:.33},{opacity:0}], options));
      }
    }
    previousRoom = open;
    if (open) {
      arrange();
      if(owner && !companion && root.dataset.collection && JSON.parse(root.dataset.collection).daily) {
        companion=Promise.all([import(versioned('/static/companion.js')),import(versioned('/static/penthouse.js'))])
          .then(([pet,art])=>pet.install(root,hero,label,art.paintDecor))
          .catch(()=>{companion=null;});
      }
      showInterior();
      menu.open = false;
      window.scrollTo(0,0);
      back.focus({preventScroll:true});
    } else if (changing && !location.hash) {
      roomLink.focus({preventScroll:true});
    } else if (location.hash === "#block" && block) {
      menu.open = true;
      window.scrollTo(0,0);
      menu.querySelector("summary").focus({preventScroll:true});
      block.scrollIntoView({block:"nearest"});
    } else if (location.hash === "#world-posts") {
      shelf.scrollIntoView();
    }
  }
  back.addEventListener("click", () => root.closeLoftPanel(""));
  window.addEventListener("hashchange", route);
  window.addEventListener("pageshow", route);
  document.addEventListener("keydown", event => {
    if (inside() && event.key === "Escape" && !document.querySelector("dialog[open]")) back.click();
  });
  document.body.classList.add("loft-ready");
  route();
})();
