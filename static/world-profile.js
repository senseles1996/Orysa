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
  roomLink.querySelector("svg").innerHTML = `
    <circle cx="12" cy="12" r="7.35" fill="currentColor" fill-opacity=".13"/>
    <path d="M5 12C-8 24 32 8 19 9M9 9l1-1"/>
    <path d="M18 1v5m-2.5-2.5h5" stroke="#fff"/>`;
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
  // Keep the two primary destinations and the identity in the same row.
  // The editor stays outside the hero so long forms never cover the model.
  const identity = make("div", "loft-idbar");
  const copy = make("div", "loft-idcopy");
  const portrait = meta.querySelector(".profile-picture");
  meta.prepend(identity);
  if (portrait) identity.append(portrait);
  const publish = document.getElementById("profile-publish");
  if (publish && owner) {
    const editor = publish.querySelector("details.composer");
    const form = editor.querySelector("form.composer-form");
    const fields = form.elements;
    const plus = (cls, name, action) => {
      const button = make("button", cls, "+");
      button.type = "button";
      button.title = name;
      button.setAttribute("aria-label", name);
      button.addEventListener("click", action);
      return button;
    };
    const chooser = make("dialog", "loft-create");
    chooser.setAttribute("aria-label", label("Додати", "Create"));
    const option = (name, action) => {
      const item = make("button", "", name);
      item.type = "button";
      item.onclick = () => { chooser.close(); action(); };
      chooser.append(item);
    };
    option(label("Новий допис","New post"), () => {
      editor.open = true;
      publish.showModal();
      if (!fields.image.files.length && !fields.body.value && !fields.poll_question.value) fields.image.click();
    });
    option(label("Додати історію","Add story"), () => document.querySelector("#profile-story input[type=file]").click());
    option(label("Скасувати","Cancel"), () => {});
    chooser.onclick = event => { if (event.target === chooser) chooser.close(); };
    publish.after(chooser);
    publish.querySelector("header button").onclick = () => publish.close();
    const add = plus("loft-story-add", label("Додати допис або історію","Create post or story"), () => chooser.showModal());
    add.setAttribute("aria-haspopup","dialog");
    const frame = make("div", "loft-story-frame");
    if (portrait) portrait.replaceWith(frame);
    else identity.prepend(frame);
    if (portrait) frame.append(portrait);
    frame.append(add);
    const updateStatus = () => {
      const scheduled = fields.status.value === "scheduled";
      fields.publish_at.required = scheduled;
      fields.publish_at.disabled = !scheduled;
      fields.publish_at.closest("label").hidden = !scheduled;
      form.querySelector("button[type=submit]").textContent = scheduled ? label("Запланувати","Schedule")
        : fields.status.value === "draft" ? label("Зберегти чернетку","Save draft") : label("Опублікувати","Publish");
    };
    fields.status.addEventListener("change", updateStatus);
    fields.publish_at.addEventListener("invalid", () => fields.publish_at.closest("details").open = true);
    updateStatus();
    form.addEventListener("formdata", event => {
      if (fields.image.files[0]?.type.startsWith("video/")) {
        event.formData.set("duets_allowed", fields.duets_allowed.checked ? "1" : "0");
      }
      if (fields.status.value === "scheduled" && fields.publish_at.value) {
        const date = new Date(fields.publish_at.value);
        if (Number.isFinite(date.getTime())) event.formData.set("publish_at", date.toISOString());
      }
    });
  }
  identity.append(copy);
  copy.append(name);
  if (handle) copy.append(handle);
  if (owner) {
    identity.append(actions);
    // Only the owner receives the private draft. Use its existing lightweight
    // poster, never a second 3D viewer. Keep the globe if the asset is absent.
    const preview = make("img", "loft-world-portrait");
    preview.alt = "";
    preview.draggable = false;
    preview.addEventListener("load", () => { preview.hidden = false; });
    preview.addEventListener("error", () => { preview.hidden = true; });
    const updatePoster = () => {
      let model;
      try { model = JSON.parse(root.dataset.studio || root.dataset.portrait || "{}").model; }
      catch { model = null; }
      preview.hidden = true;
      if (!Number.isInteger(model) || model < 1) {
        preview.removeAttribute("src");
        return;
      }
      preview.src = versioned("/static/portrait-" + model + ".webp");
    };
    roomLink.prepend(preview);
    updatePoster();
    new MutationObserver(updatePoster).observe(root, {attributes:true,attributeFilter:["data-studio"]});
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
  const readers = new Map();
  let currentReader;
  const closeReader = () => root.closeLoftPanel("");
  const close = make("button", "loft-close", label("Закрити", "Close"));
  close.type = "button";
  close.addEventListener("click", closeReader);
  dialog.addEventListener("cancel", event => {
    event.preventDefault();
    closeReader();
  });
  dialog.setAttribute("aria-label", label("Допис","Post"));
  dialog.classList.add("loft-reader");
  // A tap on the blurred backdrop returns to the gallery, just like the
  // portrait-photo dialog. Do not mistake a scroll/drag from the post for a tap.
  let backdropPress = null;
  const outsideReader = event => {
    const {left, right, top, bottom} = dialog.getBoundingClientRect();
    return event.target === dialog && (event.clientX < left || event.clientX > right ||
      event.clientY < top || event.clientY > bottom);
  };
  dialog.addEventListener("pointerdown", event => {
    backdropPress = event.isPrimary && event.button === 0 && outsideReader(event)
      ? {x: event.clientX, y: event.clientY} : null;
  });
  dialog.addEventListener("pointercancel", () => { backdropPress = null; });
  dialog.addEventListener("click", event => {
    const start = backdropPress;
    backdropPress = null;
    if (start && outsideReader(event) &&
        Math.hypot(event.clientX - start.x, event.clientY - start.y) <= 12) closeReader();
  });
  const readerBar = make("header","reader-bar");
  const readerTitle = make("strong","reader-title");
  readerBar.append(readerTitle,close);
  dialog.append(readerBar);
  main.append(dialog);
  const options = make("dialog", "loft-dialog");
  const cancel = close.cloneNode(true);
  close.setAttribute("aria-label",close.textContent);
  close.textContent="×";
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
    const caption=card.querySelector(":scope > .post-body");
    const visual=caption?.nextElementSibling;
    if (visual?.matches("img.post-image,video.post-video,.video-wrap,.duet-pair")) visual.after(caption);
    const head=card.querySelector(".post-head");
    const remove=head?.querySelector('form[action$="/delete"][data-confirm]');
    const invite=head?.querySelector('form[action$="/collab/invite"]')?.closest("details");
    if ((remove || invite) && !head.querySelector(".feed-owner")) {
      const menu=make("details","reader-options");
      const toggle=make("summary","reader-toggle","•••");
      toggle.setAttribute("aria-label",label("Дії з дописом","Post options"));
      menu.append(toggle);
      if(invite) menu.append(invite);
      if(remove){
        const button=remove.querySelector("button");
        if(button && !button.textContent.trim()) button.append(label("Видалити","Delete"));
        menu.append(remove);
      }
      head.after(menu);
    }
    card.hidden = true;
    dialog.append(card);
    const hash = "#" + card.id;
    readers.set(hash, {card, tile, title:video ? label("Відео","Video") : label("Допис","Post")});
    tile.addEventListener("click", () => root.openLoftPanel(hash));
    grid.append(tile);
  }
  function resetReader() {
    if (!currentReader) return;
    const {card} = currentReader;
    card.querySelectorAll("video, audio").forEach(media => media.pause());
    card.querySelectorAll(".reader-options[open]").forEach(menu=>{menu.open=false;});
    card.hidden = true;
    currentReader = null;
  }
  dialog.addEventListener("close", () => { if (!dialog.open) resetReader(); });
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let activeKind;
  const select = kind => {
    if (activeKind === kind) return;
    const animate = activeKind && !reduceMotion.matches;
    activeKind = kind;
    filters.querySelectorAll("button").forEach(button =>
      button.setAttribute("aria-pressed", String(button.dataset.kind === kind)));
    for (const tile of grid.children) tile.hidden = kind !== "all" && tile.dataset.kind !== kind;
    empty.textContent = grid.querySelector("button:not([hidden])") ? "" : kind === "video"
      ? label("Відео ще немає", "No videos yet") : label("Дописів ще немає", "No posts yet");
    if (animate) {
      const ink = kind === "video" ? 1 : -1;
      const direction = document.dir === "rtl" ? -ink : ink;
      const content = empty.textContent ? empty : grid;
      content.animate?.([{opacity:.45, transform:"translateX("+direction*16+"px)"},
        {opacity:1, transform:"none"}], {duration:210,easing:"cubic-bezier(.2,.7,.25,1)"});
    }
  };
  filters.querySelectorAll("button").forEach(button => button.addEventListener("click", () => select(button.dataset.kind)));
  // Only switch local filters. Saved posts are a separate private destination.
  const directionalKind = right => right !== (document.dir === "rtl") ? "video" : "all";
  filters.addEventListener("keydown",event=>{
    if(!event.target.matches("button") || !["ArrowRight","ArrowLeft"].includes(event.key)) return;
    event.preventDefault();
    const kind = directionalKind(event.key==="ArrowRight");
    select(kind);
    filters.querySelector('[data-kind="'+kind+'"]').focus({preventScroll:true});
  });
  let swipe, suppressTap=0;
  shelf.addEventListener("pointerdown",event=>{
    suppressTap=0;
    swipe=event.isPrimary && !event.button && event.clientX>24 && event.clientX<innerWidth-24
      ? {id:event.pointerId,x:event.clientX,y:event.clientY} : null;
  });
  shelf.addEventListener("pointercancel",()=>{swipe=null;});
  shelf.addEventListener("pointerup",event=>{
    const start=swipe;
    swipe=null;
    if(!start || start.id!==event.pointerId)return;
    const x=event.clientX-start.x, y=event.clientY-start.y;
    if(Math.abs(x)<44 || Math.abs(x)<1.65*Math.abs(y))return;
    suppressTap=performance.now()+380;
    select(directionalKind(x<0));
  });
  shelf.addEventListener("click",event=>{
    if(event.detail && performance.now()<suppressTap){
      event.preventDefault();
      event.stopPropagation();
    }
  },true);
  select("all");
  main.querySelector("#world-posts + .empty")?.remove();
  main.querySelector("#world-posts")?.remove();
  function inside() { return location.hash === "#world-room"; }
  // Only traverse entries created by our own controls. A shared link may
  // have an unrelated site, or no page at all, behind it.
  let returning = false;
  const ownStep = step => step?.hash === location.hash && step.page === performance.timeOrigin;
  const profileAnchor = hash => typeof hash === "string" && hash !== "#world-room" &&
    !/^#(?:piece=|wardrobe|outfit=)/.test(hash);
  function changePanel(hash, push) {
    const oldURL = location.href;
    const {loftStep, ...state} = history.state || {};
    if (push) {
      const from = location.hash;
      state.loftStep = {from, hash, page:performance.timeOrigin,
        viaRoom:inside() && ownStep(loftStep) && profileAnchor(loftStep.from)};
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
    // Gallery, studio and other in-profile anchors are also part of the
    // profile. Return to their own entry rather than leaving an extra copy
    // of the profile in the Back stack when the user closes the room.
    const steps = step?.from === hash || (!hash && profileAnchor(step?.from)) ? -1
      : (!hash && step?.viaRoom) ? -2 : 0;
    if (ownStep(step) && steps) {
      returning = true;
      history.go(steps);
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
  function route() {
    returning = false;
    const open = inside();
    // Only cards supplied by the server can be opened from a link. The
    // reader occupies one local history entry, just like the room.
    const reader = readers.get(location.hash);
    if (reader && (!dialog.open || currentReader !== reader)) {
      resetReader();
      if (reader.tile.hidden) select("all");
      readerTitle.textContent = reader.title;
      dialog.setAttribute("aria-label", reader.title);
      currentReader = reader;
      reader.card.hidden = false;
      if (!dialog.open) {
        reader.tile.focus({preventScroll:true});
        dialog.showModal();
      }
      dialog.scrollTop = 0;
    } else if (!reader && dialog.open) {
      dialog.close();
      resetReader();
    }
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
      const duration = window.orysaCueTime?.(open ? 440 : 310) ?? (reduceMotion.matches ? 0 : 340);
      if (shade.animate && duration) {
        const options = {duration, easing:"cubic-bezier(.23,.74,.26,1)"};
        // Only the artwork moves. The avatar camera, focus and touch targets stay independent.
        const labels = open ? [heading, back.querySelector("svg"), root.querySelector(".loft-room-closet svg"),
          root.querySelector(".loft-store svg")] : [heading, stats, actions];
        labels.forEach((el,i)=>{
          const cue=window.orysaMotion?.cue(el,[{opacity:.24,translate:open?"0 7px":"0 0"},
            {opacity:1,translate:"0 0"}],"roomLabel",i*30);
          if(cue)motion.push(cue);
        });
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
        motion.push(shade.animate([{opacity:0},{opacity:open ? .42 : .26,offset:.32},{opacity:0}], options));
      }
    }
    previousRoom = open;
    if(owner && !companion && root.dataset.collection && JSON.parse(root.dataset.collection).daily) {
      companion=Promise.all([import(versioned('/static/companion.js')),import(versioned('/static/penthouse.js'))])
        .then(([pet,art])=>pet.install(root,hero,label,art.paintDecor))
        .catch(()=>{companion=null;});
    }
    if (open) {
      arrange();
      menu.open = false;
      window.scrollTo(0,0);
      back.focus({preventScroll:true});
    } else if (location.hash === "#block" && block) {
      menu.open = true;
      window.scrollTo(0,0);
      menu.querySelector("summary").focus({preventScroll:true});
      block.scrollIntoView({block:"nearest"});
    } else if (location.hash === "#world-posts") {
      shelf.scrollIntoView();
    } else if (changing && profileAnchor(location.hash)) {
      roomLink.focus({preventScroll:true});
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

// The profile picture is separate from the pinned cover, avatar and local
// collection. Only a 512px square leaves the device, after explicit approval.
(() => {
  const button = document.querySelector("#world-room .profile-picture");
  if (!button || !window.HTMLDialogElement?.prototype.showModal) return;
  const room = button.closest("#world-room");
  const form = document.querySelector('form[action="/profile/edit"]');
  const owner = !!form && !!room.querySelector(".loft-closet");
  const uk = document.documentElement.lang === "uk";
  const t = (ua,en) => uk ? ua : en;
  const add = (parent, tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (tag === "button") el.type = "button";
    if (text) el.textContent = text;
    parent.append(el);
    return el;
  };
  const letters = room.querySelector(".loft-identity > span");
  let src = button.querySelector("img")?.getAttribute("src") || "";
  const edit = owner && add(form,"button","picture-edit",t("Фото профілю","Profile photo"));
  if (edit) form.prepend(edit);

  function showPortrait(path) {
    src = path;
    for (const host of [button, letters]) {
      if (!host) continue;
      const old = host.querySelector("img");
      if (!path) { old?.remove(); continue; }
      const image = old || add(host,"img","");
      image.alt = "";
      image.onerror = () => image.remove();
      if (image.getAttribute("src") !== path) image.src = path;
      else if (image.complete && !image.naturalWidth) image.remove();
    }
    if (owner) {
      const label = path ? t("Змінити фото профілю","Change profile photo") :
        t("Додати фото профілю","Add profile photo");
      button.setAttribute("aria-label",label);
      edit.textContent = label;
    }
  }
  showPortrait(src);
  const dialog = add(document.body,"dialog","picture-dialog");
  dialog.setAttribute("aria-labelledby","picture-label");
  const top = add(dialog,"header","picture-head");
  add(top,"h2","",t("Фото профілю","Profile photo")).id = "picture-label";
  const cancel = add(top,"button","picture-close","×");
  cancel.setAttribute("aria-label",t("Закрити","Close"));
  const preview = add(dialog,"img","picture-preview");
  preview.alt = "";
  const note = add(dialog,"p","picture-hint");
  const status = add(dialog,"p","picture-status");
  status.setAttribute("role","status");
  preview.onerror = () => {
    if (!preview.hidden && dialog.open) {
      preview.hidden = true;
      status.textContent = t("Фото недоступне. Оновіть сторінку.","Photo unavailable. Refresh the page.");
    }
  };
  cancel.onclick = () => dialog.close();
  dialog.onclick = e => {
    if (e.target !== dialog || cancel.disabled) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      dialog.close();
  };
  function open() {
    if (dialog.open) return;
    preview.hidden = !src;
    if (src) preview.src = src;
    status.textContent = "";
    dialog.showModal();
  }
  button.onclick = open;
  if (!owner) return;

  const input = add(dialog,"input","picture-input");
  input.type = "file";
  input.accept = "image/jpeg,image/png,image/webp,image/heic,image/heif,image/avif";
  input.hidden = true;
  const crop = add(dialog,"canvas","picture-crop");
  crop.width = crop.height = 512;
  crop.tabIndex = 0;
  crop.setAttribute("aria-label",t("Посуньте фото або скористайтеся стрілками","Drag the photo or use arrow keys"));
  const zoom = add(dialog,"input","picture-zoom");
  zoom.type = "range";
  zoom.min = "100"; zoom.max = "300"; zoom.step = "1";
  zoom.setAttribute("aria-label",t("Масштаб фото","Zoom"));
  note.before(crop,zoom);
  const controls = add(dialog,"div","picture-actions");
  const pick = add(controls,"button","picture-pick",t("Вибрати фото","Choose photo"));
  const save = add(controls,"button","picture-save",t("Зберегти","Save"));
  const remove = add(controls,"button","picture-remove",t("Видалити фото","Remove photo"));
  const ctx = crop.getContext("2d");
  let image = null, dx = 0, dy = 0, factor = 1, busy = false, operation = 0, pending;
  const touches = new Map();
  const limit = (v,max) => Math.max(-max,Math.min(max,v));
  function render() {
    if (!image) return;
    const scale = 512 / Math.min(image.naturalWidth,image.naturalHeight) * factor;
    const w = image.naturalWidth * scale, h = image.naturalHeight * scale;
    dx = limit(dx,Math.max(0,(w-512)/2)); dy = limit(dy,Math.max(0,(h-512)/2));
    ctx.fillStyle = "#231d31";
    ctx.fillRect(0,0,512,512);
    ctx.drawImage(image,(512-w)/2+dx,(512-h)/2+dy,w,h);
  }
  zoom.oninput = () => {
    const next = zoom.valueAsNumber / 100;
    dx *= next/factor; dy *= next/factor; factor = next;
    render();
  };
  crop.onkeydown = e => {
    const delta = {ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,-8],ArrowDown:[0,8]}[e.key];
    if (!delta || busy) return;
    e.preventDefault(); dx += delta[0]; dy += delta[1]; render();
  };
  crop.onpointerdown = e => {
    if (busy || e.button !== 0 || touches.size >= 2) return;
    crop.setPointerCapture(e.pointerId);
    touches.set(e.pointerId,e);
  };
  crop.onpointermove = e => {
    const last = touches.get(e.pointerId);
    if (!last || busy) return;
    touches.set(e.pointerId,e);
    if (touches.size === 2) {
      const other = [...touches.values()].find(p => p.pointerId !== e.pointerId);
      const distance = p => Math.hypot(p.clientX-other.clientX,p.clientY-other.clientY);
      zoom.value = Math.round(zoom.valueAsNumber * distance(e) / Math.max(1,distance(last)));
      zoom.oninput();
    } else {
      const ratio = 512 / crop.clientWidth;
      dx += (e.clientX-last.clientX)*ratio; dy += (e.clientY-last.clientY)*ratio;
      render();
    }
  };
  crop.onlostpointercapture = crop.onpointerup = crop.onpointercancel = e => touches.delete(e.pointerId);
  const visibility = t("Фото бачитимуть ті, кому доступний повний профіль.",
    "People with access to your full profile can see this photo.");
  function reset() {
    operation++;
    image = null;
    input.value = "";
    touches.clear();
    ctx.clearRect(0,0,512,512);
    preview.hidden = !src;
    preview.removeAttribute("src");
    crop.hidden = zoom.hidden = save.hidden = true;
    remove.hidden = !src;
    remove.textContent = t("Видалити фото","Remove photo");
    note.textContent = visibility;
    status.textContent = "";
  }
  reset();
  function editPicture() {
    open();
    if (!src) input.click();
  }
  button.onclick = edit.onclick = editPicture;
  pick.onclick = () => input.click();
  const invalid = t("Не вдалося відкрити фото. Спробуйте JPEG або PNG.",
    "Cannot open this photo. Try a JPEG or PNG.");
  input.onchange = async () => {
    const file = input.files?.[0];
    input.value = "";
    if (!file || busy) return;
    const ticket = ++operation;
    if (file.size > 32*1024*1024 || !/^image\/(jpeg|png|webp|heic|heif|avif)$/i.test(file.type)) {
      status.textContent = t("Оберіть фото до 32 МБ у форматі JPEG, PNG, WebP, AVIF або HEIC.",
        "Choose a JPEG, PNG, WebP, AVIF or HEIC photo up to 32 MB.");
      return;
    }
    const candidate = new Image();
    const url = URL.createObjectURL(file);
    status.textContent = t("Відкриваємо фото…","Opening photo…");
    try {
      candidate.src = url;
      await candidate.decode();
      if (ticket !== operation || !dialog.open) return;
      image = candidate;
      status.textContent = "";
      preview.hidden = remove.hidden = true;
      crop.hidden = zoom.hidden = save.hidden = false;
      note.textContent = t("Перетягуйте фото та змінюйте масштаб. ","Drag and zoom to adjust the crop. ") + visibility;
      factor = 1; dx = dy = 0; zoom.value = 100;
      render();
    } catch {
      if (ticket === operation) status.textContent = invalid;
    } finally {
      URL.revokeObjectURL(url);
    }
  };
  function lock(value) {
    busy = value;
    for (const el of [save,remove,cancel,pick,zoom]) el.disabled = value;
  }
  async function submit(deleting) {
    if (busy || !button.isConnected) return;
    lock(true);
    const ticket = ++operation;
    pending = new AbortController();
    const timeout = setTimeout(() => pending.abort(),18000);
    status.textContent = t("Зберігаємо…","Saving…");
    try {
      const body = deleting ? null : await new Promise(resolve => crop.toBlob(resolve,"image/jpeg",.91));
      if (!deleting && !body) throw Error();
      if (ticket !== operation || !button.isConnected) return;
      const headers = {"Accept":"application/json","X-CSRF-Token":csrfToken(),
        "X-Photo-Revision":src ? src.split("/").pop().split(".")[0] : "new"};
      if (body) headers["Content-Type"] = "image/jpeg";
      const response = await fetch("/settings/profile-photo"+(deleting?"/remove":""),{
        method:"POST",body,headers,credentials:"same-origin",cache:"no-store",redirect:"error",signal:pending.signal
      });
      const result = await response.json();
      if (ticket !== operation || !button.isConnected) return;
      if (!response.ok || !result.ok) {
        const errors = {
          401:t("Увійдіть у свій акаунт.","Sign in to your account."),
          403:t("Перевірте доступ та оновіть сторінку.","Check permissions and refresh the page."),
          409:t("Фото вже змінилося. Оновіть сторінку.","The photo changed elsewhere. Refresh the page."),
          429:t("Забагато спроб. Спробуйте за хвилину.","Too many attempts. Try again in a minute."),
          503:t("Не вдалося обробити фото. Спробуйте пізніше.","Cannot process this photo. Try again later."),
          507:t("Недостатньо місця для збереження.","Not enough storage.")
        };
        status.textContent = errors[response.status] || invalid;
        return;
      }
      showPortrait(deleting ? "" : "/profile-photo/"+result.revision+".jpg");
      for (const canvas of document.querySelectorAll("canvas[data-person]")) {
        if (canvas.dataset.person !== button.dataset.person) continue;
        canvas.dataset.picture = src;
        paintIdentity(canvas);
      }
      dialog.close();
    } catch {
      if (ticket === operation) status.textContent = t("Не вдалося зберегти. Спробуйте ще раз.","Could not save. Try again.");
    } finally {
      clearTimeout(timeout);
      lock(false);
    }
  }
  save.onclick = () => submit(false);
  remove.onclick = () => {
    if (remove.dataset.confirmed) return submit(true);
    remove.dataset.confirmed = "1";
    remove.textContent = t("Так, видалити","Yes, remove");
    note.textContent = t("Видалити фото профілю? Дописи й обкладинка залишаться.",
      "Remove your profile photo? Posts and cover will remain.");
  };
  dialog.oncancel = e => { if (busy) e.preventDefault(); };
  dialog.onclose = () => { delete remove.dataset.confirmed; reset(); };
  window.addEventListener("pagehide", () => {
    pending?.abort();
    dialog.close();
    reset();
  });
})();
