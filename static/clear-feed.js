// The signed-in home page keeps its native form, draft values and privacy checks.
(() => {
  const home = document.querySelector("main > .home-filters");
  const editor = document.querySelector(".feed-actions details.composer");
  const reading = document.body.classList.contains("notice-post");
  const main = home?.parentElement || (reading ? document.querySelector("main.container") : null);
  if (!main || location.pathname !== "/") return;
  const uk = document.documentElement.lang === "uk";
  const localCopy = uk || document.documentElement.lang === "en";
  const label = (ua, en) => uk ? ua : en;
  let hasDraft = () => false;
  // A sideways stroke on the mode strip switches feeds. Leave screen edges
  // to iOS, overflow to native scrolling and all media gestures untouched.
  if (home) {
    const modes = [...home.querySelectorAll('a[href^="/?feed="]')];
    const active = modes.findIndex(link => link.hasAttribute("aria-current"));
    let start;
    home.addEventListener("touchstart", event => {
      const point = event.touches[0];
      start = event.touches.length === 1 && active >= 0 &&
        point.clientX > 24 && point.clientX < innerWidth - 24 &&
        home.scrollWidth <= home.clientWidth ? point : null;
    }, {passive:true});
    home.addEventListener("touchcancel", () => { start = null; });
    home.addEventListener("touchend", event => {
      if (!start) return;
      const dx = event.changedTouches[0].clientX - start.clientX;
      const dy = event.changedTouches[0].clientY - start.clientY;
      start = null;
      if (Math.abs(dx) < Math.max(48, Math.abs(dy) * 2)) return;
      event.preventDefault();
      if (editor?.open || hasDraft() || main.querySelector(".comment-form input[name=body]:not(:placeholder-shown)")) return;
      const forward = getComputedStyle(home).direction === "rtl" ? 1 : -1;
      modes[active + Math.sign(dx) * forward]?.click();
    }, {passive:false});
  }

  const news = main.querySelector("#news-feed");
  if (news) {
    mountNews(news);
    return;
  }
  function feedBounds() {
    const viewport = window.visualViewport;
    const bar = document.querySelector(".topbar")?.getBoundingClientRect();
    const dock = document.querySelector("nav.bottom-nav")?.getBoundingClientRect();
    const top = Math.max(viewport?.offsetTop || 0, bar?.bottom || 0);
    const end = viewport ? viewport.offsetTop + viewport.height : innerHeight;
    const bottom = dock?.height && dock.top >= top && dock.top < end ? dock.top : end;
    return {top, bottom};
  }
  // Anchor both native post menus to their action row. Measure the actual
  // panel after limiting its height, because long share lists and a short
  // viewport can otherwise push it behind the header or bottom navigation.
  let openMenu, menuFrame, settleUntil = 0;
  const menuObserver = typeof ResizeObserver === "function" ?
    new ResizeObserver(() => scheduleMenuPlacement()) : null;
  function placeMenu() {
    if (!openMenu?.open || !openMenu.isConnected) return;
    const panel = openMenu.querySelector(":scope > div");
    const row = openMenu.closest(".post-actions")?.getBoundingClientRect();
    if (!panel || !row) return;
    const floating = !!panel.showPopover && panel.matches(":popover-open");
    if (!floating && !panel.offsetParent) return;
    const {top,bottom} = feedBounds();
    const room = Math.max(0, bottom - top);
    const gap = Math.min(12, room / 4);
    const above = row.top - top;
    const below = bottom - row.bottom;
    const goesBelow = below > above;
    const sideRoom = Math.max(above, below) - 2 * gap;
    // When very little room remains on either side, prioritize a scrollable
    // visible menu over preserving the anchor's exact vertical alignment.
    const usable = Math.max(0, Math.floor(Math.min(room - 2 * gap,
      sideRoom >= 64 ? sideRoom : room - 2 * gap)));
    openMenu.classList.toggle("feed-below", goesBelow);
    openMenu.style.setProperty("--menu-height", usable + "px");
    panel.style.boxSizing = "border-box";
    panel.style.minHeight = "0";
    panel.style.setProperty("max-height", usable + "px", "important");
    if (floating) {
      const rtl = getComputedStyle(openMenu).direction === "rtl";
      const alignRight = openMenu.matches(".share-menu") !== rtl;
      const width = panel.getBoundingClientRect().width;
      const left = Math.max(4, Math.min(innerWidth - width - 4,
        alignRight ? row.right - width : row.left));
      panel.style.setProperty("left", left + "px", "important");
    }
    panel.style.bottom = "auto";
    panel.style.overflowAnchor = "none";
    let offset = Number.parseFloat(panel.style.top);
    if (!Number.isFinite(offset)) {
      offset = 0;
      panel.style.top = "0px";
    }
    // Correct from the measured on-screen position rather than jumping to
    // zero every frame. This avoids perturbing scroll anchoring on long posts.
    const actual = panel.getBoundingClientRect();
    const height = actual.height;
    const desired = goesBelow ? row.bottom + gap : row.top - gap - height;
    const target = Math.min(Math.max(desired, top + gap),
      Math.max(top + gap, bottom - gap - height));
    if (floating) {
      panel.style.setProperty("top", target + "px", "important");
    } else if (Math.abs(target - actual.top) > 0.1) {
      panel.style.top = (offset + target - actual.top) + "px";
    }
  }
  main.addEventListener("toggle", event => {
    const menu = event.target;
    if (!menu.matches(".post-actions > :is(.reaction-menu,.share-menu)")) return;
    if (menu.open) {
      if (openMenu && openMenu !== menu) openMenu.open = false;
      menuObserver?.disconnect();
      openMenu = menu;
      // The story shelf and fonts can shift a post
      // without resizing the post itself or producing a scroll event.
      settleUntil = performance.now() + 1000;
      const panel = menu.querySelector(":scope > div");
      // Use viewport coordinates in the top layer, independent of the
      // post's transforms, containment, scroll position or stacking context.
      if (panel?.showPopover && menu.isConnected) {
        panel.popover = "manual";
        if (!panel.matches(":popover-open")) panel.showPopover();
      }
      placeMenu();
      if (panel) menuObserver?.observe(panel);
      const row = menu.closest('.post-actions');
      if (row) menuObserver?.observe(row);
      const post = menu.closest("article.post");
      if (post) menuObserver?.observe(post);
      for (const bar of document.querySelectorAll('.topbar, nav.bottom-nav')) menuObserver?.observe(bar);
      scheduleMenuPlacement();
    } else {
      const panel = menu.querySelector(":scope > div");
      if (panel?.hasAttribute("popover")) {
        if (panel.matches(":popover-open")) panel.hidePopover();
        panel.removeAttribute("popover");
      }
      for (const property of ["left","box-sizing","min-height","max-height","top","bottom","overflow-anchor"]) {
        panel?.style.removeProperty(property);
      }
      menu.style.removeProperty("--menu-height");
      menu.classList.remove("feed-below");
      if (openMenu === menu) {
        openMenu = null;
        cancelAnimationFrame(menuFrame);
        menuFrame = 0;
        menuObserver?.disconnect();
      }
    }
  }, true);
  // A keyboard, expanding share list or scroll can change the available
  // space. Coalesce all geometry updates to one measurement per frame.
  function scheduleMenuPlacement() {
    if (!openMenu?.open || !openMenu.isConnected || menuFrame) return;
    menuFrame = requestAnimationFrame(now => {
      menuFrame = 0;
      placeMenu();
      if (now < settleUntil) scheduleMenuPlacement();
    });
  }
  // On supported browsers continue to follow late shifts without a
  // perpetual animation loop. Menu positioning does not affect layout flow.
  if (window.PerformanceObserver?.supportedEntryTypes?.includes("layout-shift")) {
    const shifts = new PerformanceObserver(scheduleMenuPlacement);
    shifts.observe({type:"layout-shift"});
    window.addEventListener("orysa:depart", () => shifts.disconnect(), {once:true});
  }
  window.addEventListener("resize", scheduleMenuPlacement);
  window.addEventListener("scroll", scheduleMenuPlacement, {passive:true});
  // Scroll anchoring and nested scrolling can move the row without resizing it.
  document.addEventListener("scroll", event => {
    if (!openMenu?.contains(event.target)) scheduleMenuPlacement();
  }, {capture:true,passive:true});
  window.visualViewport?.addEventListener("resize", scheduleMenuPlacement);
  window.visualViewport?.addEventListener("scroll", scheduleMenuPlacement, {passive:true});
  main.addEventListener("pointerdown", event => {
    if (openMenu && !openMenu.contains(event.target)) openMenu.open = false;
  });
  main.addEventListener("keydown", event => {
    if (event.key !== "Escape" || !openMenu?.open || event.defaultPrevented) return;
    openMenu.open = false;
    openMenu.querySelector("summary").focus({preventScroll:true});
  });

  // Only reposition a focused reply if the keyboard or dock covers it.
  function keepReplyVisible() {
    const entry = document.activeElement?.closest("article.post > .comment-form");
    if (!entry || window.visualViewport?.scale > 1) return;
    const rect = entry.getBoundingClientRect();
    const {top,bottom} = feedBounds();
    const dy = rect.bottom > bottom - 8 ? rect.bottom - bottom + 8 : Math.min(0, rect.top - top - 8);
    if (dy) scrollBy({top:dy, behavior:"instant"});
  }
  main.addEventListener("focusin", event => {
    if (event.target.matches("article.post > .comment-form input")) requestAnimationFrame(keepReplyVisible);
  });
  window.visualViewport?.addEventListener("resize", keepReplyVisible);
  // A notification opens the same post card without the feed chrome.
  // Keep shared reading controls, but never clamp the standalone caption.
  function polishPost(post) {
    const bar = post.querySelector(":scope > .post-actions");
    const save = bar?.querySelector(".share-menu-body button[data-bookmark]");
    if (save) bar.append(save);
    const head = post.querySelector(":scope > .post-head");
    const author = head?.querySelector(".author-name");
    const avatar = head?.querySelector(":scope > .avatar-mini");
    if (avatar && author && !avatar.matches("a")) {
      const link = document.createElement("a");
      link.href = author.href;
      link.className = "feed-portrait";
      link.setAttribute("aria-label",author.textContent.trim());
      avatar.before(link);
      link.append(avatar);
    }
  }
  if (reading) {
    main.querySelectorAll(":scope > article.post").forEach(polishPost);
    return;
  }
  if (!editor) return;
  const form = editor.querySelector(".composer-form");
  const controls = form.elements;
  const field = name => controls.namedItem(name);
  const upload = field("image"), alt = field("image_alt");
  const audience = field("audience"), mode = field("status"), when = field("publish_at");
  const duets = field("duets_allowed"), captions = field("captions");
  const more = form.querySelector(".composer-more");
  const submit = form.querySelector("button[type=submit]");
  const title = editor.querySelector(".composer-prompt");
  const publishText = submit.textContent;
  const body = field("body");
  hasDraft = () => Boolean(body.value.trim() || upload.files.length ||
    ["poll_question","poll_option_1","poll_option_2","poll_option_3","poll_option_4"].some(name => field(name).value.trim()) ||
    audience.value !== "public" || mode.value !== "published");
  const isVideo = () => {
    const file = upload.files?.[0];
    return Boolean(file && (file.type.startsWith("video/") || /\.(mp4|webm)$/i.test(file.name)));
  };
  if (uk) {
    home.setAttribute("aria-label", "Режим стрічки");
    home.querySelector('[href="/?feed=following"]').textContent = "Підписки";
    const live = main.querySelector('.home-links a[href="/live"]');
    if (live) live.lastChild.textContent = "Наживо";
  }
  const sections = main.querySelector(".feed-sections");
  sections.textContent = label("Ще", "More");
  sections.setAttribute("aria-label", label("Ще — студія та ефіри", "More — studio and live"));
  const posts = main.querySelectorAll(":scope > article.post");

  // A feed preference affects presentation on this device only. Keep the
  // author's original media available in the full-size viewer in both modes.
  const stream = main;
  let compact = false;
  const preference = "orysa:feed:compact";
  try { compact = localStorage.getItem(preference) === "1"; } catch (_) {}
  const topNav = document.querySelector(".topbar .nav");
  const density = document.createElement("button");
  density.className = "feed-density";
  density.type = "button";
  density.setAttribute("aria-label",label("Компактна стрічка","Compact feed"));
  const glyph = path => '<svg width="22" height="22" aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" fill="none">'+path+'</svg>';
  density.innerHTML = glyph('<rect x="3" y="3" width="18" height="7" rx="2.4"/><rect x="3" y="14" width="18" height="7" rx="2.4"/>');
  const hint = document.createElement("span");
  hint.className = "feed-density-label";
  hint.setAttribute("role","status");
  let dismiss;
  function setDensity() {
    stream.classList.toggle("feed-compact",compact);
    density.setAttribute("aria-pressed", String(compact));
    density.title = compact ? label("Повний розмір фото", "Full-size photos") : density.getAttribute("aria-label");
  }
  density.onclick = () => {
    const line = Math.max(document.querySelector(".topbar")?.getBoundingClientRect().bottom || 0, 0) + 24;
    const anchor = [...stream.querySelectorAll(":scope > article.post")].find(post => post.getBoundingClientRect().bottom > line);
    const before = anchor?.getBoundingClientRect().top;
    compact = !compact;
    try { localStorage.setItem(preference,compact ? "1" : "0"); } catch (_) {}
    setDensity();
    if (anchor && before < innerHeight && scrollY > 0) {
      const y = anchor.getBoundingClientRect().top;
      scrollBy({top:y-Math.max(line-anchor.offsetHeight+52,before),behavior:"instant"});
    }
    hint.textContent = compact ? label("Компактна стрічка", "Compact feed") : label("Повний розмір фото", "Full-size photos");
    clearTimeout(dismiss);
    dismiss = setTimeout(() => { hint.textContent=""; },1900);
  };
  setDensity();

  // Mutating a sibling while ResizeObserver delivers entries can invalidate
  // the parent and cause a second layout in the same delivery cycle.
  const pendingCaptions = new Set();
  let captionFrame = 0;
  const captionResize = window.ResizeObserver && new ResizeObserver(entries => {
    for (const {target} of entries) pendingCaptions.add(target);
    if (!captionFrame) captionFrame = requestAnimationFrame(updateCaptions);
  });
  function updateCaptions() {
    captionFrame = 0;
    for (const target of pendingCaptions) {
      if (!target.isConnected) continue;
      const more = target.nextElementSibling;
      if (more?.classList.contains("feed-read") && !target.classList.contains("caption-open")) {
        more.hidden = target.scrollHeight <= target.clientHeight + 2;
      }
    }
    pendingCaptions.clear();
  }
  function enhance(post) {
    if (!post.matches?.("article.post") || post.dataset.feedReady) return;
    const existing = post.querySelector(":scope > .feed-caption");
    if (existing) {
      captionResize?.observe(existing);
      post.dataset.feedReady = "1";
      return;
    }
    post.dataset.feedReady = "1";
    if (topNav && !density.isConnected) {
      topNav.prepend(density);
      topNav.after(hint);
    }
    polishPost(post);
    const caption = post.querySelector(":scope > .post-body");
    if (!caption || !captionResize || (caption.textContent.length < 54 && !caption.textContent.includes("\n"))) return;
    const more = document.createElement("button");
    more.type = "button";
    more.className = "feed-read";
    caption.id ||= post.id + "-caption";
    more.setAttribute("aria-controls",caption.id);
    caption.classList.add("feed-caption");
    const change = open => {
      if(open && !caption.classList.contains("caption-open")){
        const start=caption.clientHeight;
        caption.classList.add("caption-open");
        const gap=caption.clientHeight-start;
        if(gap>0)window.orysaMotion?.cue(caption,[{clipPath:'inset(0 0 '+gap+'px 0)'},{clipPath:'inset(0)'}],"caption");
      }else caption.classList.toggle("caption-open",open);
      more.setAttribute("aria-expanded",String(open));
      more.textContent = open ? label("Згорнути", "Show less") : label("Читати далі", "Read more");
    };
    change(false);
    more.hidden = true;
    caption.after(more);
    more.onclick = () => {
      const open = !caption.classList.contains("caption-open");
      change(open);
      if (!open && caption.getBoundingClientRect().top < feedBounds().top)
        caption.scrollIntoView({block:"center",behavior:"instant"});
    };
    caption.addEventListener("focusin", () => change(true));
    captionResize.observe(caption);
  }
  posts.forEach(enhance);
  new MutationObserver(records => {
    for (const {addedNodes,removedNodes} of records) {
      for (const node of removedNodes) {
        if (!node.isConnected && node.matches?.("article.post")) {
          const caption = node.querySelector(".feed-caption");
          if (caption) captionResize?.unobserve(caption);
          delete node.dataset.feedReady;
        }
      }
      for (const node of addedNodes) if (node.nodeType === 1) enhance(node);
    }
  }).observe(stream,{childList:true});

  function replaceLabel(node, text) {
    const first = [...node.childNodes].find(child =>
      child.nodeType === Node.TEXT_NODE && child.textContent.trim());
    if (first) first.textContent = text;
  }
  const picker = upload.closest("label");
  if (localCopy) replaceLabel(picker, label("Фото чи відео", "Photo or video"));
  const prompt = editor.querySelector(".composer-hint");
  const idea = document.createElement("details");
  idea.className = "post-idea";
  const tip = document.createElement("summary");
  tip.textContent = label("Ідея дня", "Daily idea");
  prompt.textContent = prompt.textContent.split(/:\s*/).slice(1).join(": ").trim() || prompt.textContent;
  idea.append(tip, prompt);
  const poll = form.querySelector(".poll-composer");
  if (localCopy) poll.querySelector("summary").textContent = label("Опитування", "Poll");
  const pair = document.createElement("div");
  pair.className = "post-tools";
  poll.before(pair);
  pair.append(poll, idea);
  // Keep the audience visible even when timing is collapsed.
  const people = audience.closest("label");
  replaceLabel(people, label("Хто побачить", "Audience"));
  audience.options[0].textContent = label("Усі", "Everyone");
  audience.options[1].textContent = label("Близькі друзі", "Close friends");
  audience.setAttribute("aria-label", label("Хто побачить допис", "Audience for this post"));
  const timing = mode.closest("label");
  replaceLabel(timing, label("Коли опублікувати", "When to publish"));
  mode.options[0].textContent = label("Зараз", "Now");
  mode.options[1].textContent = label("Чернетка", "Draft");
  mode.options[2].textContent = label("За розкладом", "Schedule");
  const calendar = when.closest("label");
  replaceLabel(calendar, label("Місцевий час · до 30 днів", "Local time · within 30 days"));
  const timingLabel = more.querySelector("summary");
  form.querySelector(".composer-actions").prepend(people);
  const videoTools = document.createElement("details");
  videoTools.className = "post-video-tools";
  const videoTitle = document.createElement("summary");
  videoTitle.textContent = label("Субтитри та дуети", "Captions and duets");
  const permission = duets.closest("label");
  replaceLabel(permission, label(" Дозволити дуети", " Allow duets"));
  const transcript = captions.closest("label");
  replaceLabel(transcript, label("Субтитри", "Captions"));
  captions.placeholder = label("Текст мовлення у відео", "Spoken words in the video");
  videoTools.append(videoTitle, permission, transcript);
  pair.before(videoTools);
  form.querySelector(".attachment-preview").after(alt);
  if (localCopy) alt.placeholder = label("Опис фото для озвучення", "Describe the photo for screen readers");

  const summary = editor.querySelector("summary");
  function refresh() {
    const scheduled = mode.value === "scheduled", draft = mode.value === "draft";
    const video = isVideo();
    const photo = !video && upload.files.length > 0;
    alt.hidden = alt.disabled = !photo;
    videoTools.hidden = !video;
    captions.disabled = !video;
    calendar.hidden = when.disabled = !scheduled;
    when.required = scheduled;
    const localTime = scheduled && when.value ? " · " + when.value.replace("T", " ") : "";
    timingLabel.textContent = scheduled ? mode.selectedOptions[0].textContent + localTime :
      draft ? label("Чернетка", "Draft") : label("Час і чернетки", "Timing and drafts");
    submit.textContent = scheduled ? label("Запланувати", "Schedule") :
      draft ? label("Зберегти", "Save draft") : publishText;
    title.textContent = editor.open ? label("Новий допис", "New post")
      : hasDraft() ? label("Продовжити", "Resume") : label("Допис", "Post");
  }
  // An unchecked HTML checkbox is otherwise absent, which the server treats as consent.
  form.addEventListener("formdata", event => {
    if (isVideo()) event.formData.set("duets_allowed", duets.checked ? "1" : "0");
    if (mode.value === "scheduled" && when.value) {
      const date = new Date(when.value);
      if (Number.isFinite(date.getTime())) event.formData.set("publish_at", date.toISOString());
    }
  });
  when.addEventListener("invalid", () => { more.open = true; });
  editor.addEventListener("toggle", () => {
    refresh();
    if (editor.open && document.activeElement === summary) body.focus({preventScroll:true});
  });
  editor.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented || event.isComposing) return;
    const nested = event.target.closest("details");
    const panel = nested?.open ? nested : editor;
    panel.open = false;
    panel.querySelector("summary").focus();
  });
  form.addEventListener("change", refresh);
  form.addEventListener("reset", () => queueMicrotask(refresh));
  window.addEventListener("pageshow", refresh);
  refresh();

  // Keep the native editor for the dock and deep links. The story preview
  // lives in its form, so only the file label may be hidden.
  const storyForm = main.querySelector("form.story-add");
  if (storyForm) {
    const row = storyForm.closest(".stories-row");
    document.body.append(storyForm);
    if (row && !row.querySelector("a.story-ring")) row.hidden = true;
  }
  if (document.querySelector(".fluid-plus")) main.classList.add("quiet-feed");

  // Only a reader's tap may replace a timeline. Check for new public-to-me
  // items, never load a second full page or shift content while reading.
  const arrivals = main.querySelector(":scope > .feed-arrivals");
  if (arrivals) {
    const {stream:mode,since,last} = arrivals.dataset;
    const url = "/api/feed/updates?" + new URLSearchParams({mode,since,last});
    const refreshLink = document.createElement("a");
    refreshLink.href = "/?feed=" + (mode === "following" ? "following" : "all");
    refreshLink.className = "feed-fresh";
    refreshLink.innerHTML = glyph('<path d="M12 20V4m-7 7 7-7 7 7"/>');
    refreshLink.append(label("Нові дописи","New posts"));
    refreshLink.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (editor.open || hasDraft() || main.querySelector('.comment-form input[name=body]:not(:placeholder-shown), .share-menu textarea:not(:placeholder-shown)')) {
        event.preventDefault();
        showToast(label("Спершу збережи або надішли чернетку", "Save or send your draft first"));
        return;
      }
      if (window.OrysaNavigation && window.OrysaRadio?.portable) {
        event.preventDefault();
        window.OrysaNavigation.visit(refreshLink.href);
      } else window.scrollTo({top:0,behavior:"instant"});
    };
    let timer, controller, hidden = false;
    function cancel() {
      clearTimeout(timer);
      controller?.abort();
      controller = null;
    }
    function schedule(delay) {
      clearTimeout(timer);
      if (!hidden && main.isConnected && !document.hidden && navigator.onLine !== false)
        timer = setTimeout(check,delay);
    }
    async function check() {
      if (hidden || document.hidden || !main.isConnected || controller) return;
      const request = controller = new AbortController();
      const timeout = setTimeout(() => request.abort(),7500);
      try {
        const result = await fetch(url,{signal:request.signal,cache:"no-store"});
        if (result.status === 401) { arrivals.replaceChildren(); hidden = true; return; }
        if (!result.ok) throw Error();
        const data = await result.json();
        if (controller !== request || !main.isConnected) return;
        if (data.new === true && !refreshLink.isConnected) arrivals.append(refreshLink);
        if (!data.new) arrivals.replaceChildren();
      } catch (_) {
        // Keep the loaded page usable while connectivity is poor.
      } finally {
        clearTimeout(timeout);
        if (controller === request) {
          controller = null;
          schedule(navigator.connection?.saveData ? 180000 : 60000);
        }
      }
    }
    document.addEventListener("visibilitychange", () => document.hidden ? cancel() : schedule(1200));
    window.addEventListener("pagehide", () => {hidden=true;cancel();});
    window.addEventListener("pageshow", e => {if(e.persisted){hidden=false;schedule(1200);}});
    window.addEventListener("offline",cancel);
    window.addEventListener("online",() => schedule(1200));
    schedule(navigator.connection?.saveData ? 180000 : 60000);
  }
  // Keep the fashion and photo feature separate from news and subscriptions.
  const params = new URLSearchParams(location.search);
  if (params.has("before") || Number(params.get("page") || 1) !== 1 ||
      params.get("feed") === "following" || (posts.length && params.get("feed") !== "foryou")) return;
  const rail = document.createElement("section");
  rail.className = "orysa-editions";
  rail.setAttribute("aria-label", label("Добірка Orysa", "Orysa picks"));
  const collection = [
    ["world-loft", label("Світло на стіні", "Window light")],
    ["penthouse", label("Місто у відображенні", "City reflections")],
    ["riviera", label("День на узбережжі", "A day on the coast")]
  ];
  const now = new Date();
  const day = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / 86400000;
  const [asset, ideaText] = collection[day % collection.length];
  const card = document.createElement("article");
  const art = new Image();
  art.alt = "";
  art.loading = "lazy";
  art.onerror = () => card.remove();
  art.src = "/static/" + asset + ".webp";
  const tag = document.createElement("small");
  tag.textContent = label("Ідея для фото", "Photo idea");
  const heading = document.createElement("h2");
  heading.textContent = ideaText;
  const respond = document.createElement("button");
  respond.type = "button";
  respond.innerHTML = glyph('<path d="M12 5v14M5 12h14"/>');
  respond.append(label("Взяти ідею","Use this idea"));
  respond.setAttribute("aria-label",label("Почати допис з цієї ідеї", "Start a post from this idea"));
  respond.onclick = () => {
    if (!hasDraft() && !body.value) {
      body.value = ideaText + " — ";
      body.dispatchEvent(new Event("input", {bubbles:true}));
    }
    editor.open = true;
    editor.scrollIntoView({block:"start"});
    body.focus({preventScroll:true});
  };
  card.append(art, tag, heading, respond);
  const film = document.createElement("article");
  film.className = "edition-film";
  const clip = document.createElement("video");
  const caption = document.createElement("small");
  clip.playsInline = true;
  clip.preload = "none";
  idea.addEventListener("toggle", () => {
    if (idea.open && !clip.poster) clip.poster = "/static/sofia-feed.webp";
  });
  clip.src = "/static/sofia-feed.mp4";
  caption.textContent = label("Orysa · Силует у русі","Orysa · Silhouette in motion");
  clip.setAttribute("aria-label", caption.textContent);
  clip.onerror = () => {
    if (!clip.error) return;
    closeFilm();
    showToast(label("Не вдалося відтворити відео. Спробуй інший ролик.", "Cannot play this video. Try another clip."));
    playFilm.textContent = label("Інші відео","More videos");
    playFilm.onclick = () => location.assign("/watch?mode=channels");
  };
  const filmTitle = document.createElement("h2");
  filmTitle.textContent = label("Силует у русі","Silhouette in motion");
  caption.textContent = "Orysa Studio";
  const playFilm = document.createElement("button");
  playFilm.type = "button";
  playFilm.innerHTML = glyph('<path d="M6 4v16l13-8Z" fill="currentColor"/>');
  playFilm.append(label("Дивитися", "Watch"));
  const back = document.createElement("button");
  back.className = "film-back";
  back.type = "button";
  back.textContent = "×";
  back.setAttribute("aria-label",label("Закрити відео","Close video"));
  const closeFilm = () => {
    clip.pause();
    clip.controls = false;
    film.classList.remove("playing");
    playFilm.focus({preventScroll:true});
  };
  playFilm.onclick = () => {
    film.classList.add("playing");
    clip.controls = true;
    clip.play().catch(() => { if (!clip.error) showToast(label("Натисни ▶ у відео", "Tap ▶ in the player")); });
    back.focus({preventScroll:true});
  };
  back.onclick = closeFilm;
  film.onkeydown = event => {
    if (event.key === "Escape" && film.classList.contains("playing")) {
      event.preventDefault();
      closeFilm();
    }
  };
  film.append(clip, caption, filmTitle, playFilm, back);
  rail.append(card, film);
  // The existing daily-idea disclosure owns both previews. They never
  // interrupt reading or replace the compact empty state.
  idea.append(rail);
  const pauseIfClosed = () => { if (!editor.open || !idea.open) clip.pause(); };
  editor.addEventListener("toggle", pauseIfClosed);
  idea.addEventListener("toggle", pauseIfClosed);
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting && document.pictureInPictureElement !== clip) clip.pause();
  });
  observer.observe(clip);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && document.pictureInPictureElement !== clip) clip.pause();
  });
  window.addEventListener("pagehide", () => { observer.disconnect(); clip.pause(); });
  window.addEventListener("pageshow", () => observer.observe(clip));

  // News has its own vertical timeline. Never move the item being read.
  function mountNews(root) {
    const list = root.querySelector(".news-list");
    const state = root.querySelector(".news-state");
    const update = root.querySelector(".news-update");
    const locale = document.documentElement.lang;
    const clock = new Intl.DateTimeFormat(locale, {hour:"2-digit", minute:"2-digit"});
    const calendar = new Intl.DateTimeFormat(locale, {day:"numeric", month:"long"});
    let next, timer, request, signature = "", due = 0, away = false;
    const button = () => {
      update.hidden = false;
      update.textContent = next ? label("↑  Нові публікації", "↑  New stories") :
        label("Спробувати ще", "Try again");
    };
    const modeBar = root.querySelector(".news-modes");
    const all = modeBar.querySelector('[data-topic="all"]');
    all.textContent = label("Головне", "Top");
    const star = '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linejoin="round"><path d="m12 2.7 3 6 6.6 1-4.8 4.7 1.1 6.6-5.9-3.1L6.1 21l1.1-6.6-4.8-4.7 6.6-1Z"/></svg>';
    const channels = document.createElement("button");
    channels.type = "button";
    channels.dataset.topic = "channels";
    channels.title = label("Обрані канали", "Favorite channels");
    channels.setAttribute("aria-label", channels.title);
    channels.innerHTML = star;
    all.after(channels);

    // Device-local preferences, separate for each profile and for signed-out readers.
    const owner = document.querySelector('body > nav.bottom-nav:not([data-guest]) a[href^="/profile/"]');
    const preferenceKey = "orysa:news:channels:" + (owner?.pathname || "guest");
    const favorites = new Set();
    try {
      const saved = JSON.parse(localStorage.getItem(preferenceKey));
      if (Array.isArray(saved)) for (const name of saved) if (typeof name === "string") favorites.add(name);
    } catch {}
    // A bookmark is one article. A star follows every story from a source.
    // Store only the citation, never the publisher's text, images or embed.
    const bookmark = '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" ' +
      'stroke-linejoin="round"><path d="M6 4q0-1 1-1h10q1 0 1 1v17l-6-4-6 4Z"/></svg>';
    const savedKey = "orysa:news:saved:" + (owner?.pathname || "guest");
    const library = new Map();
    try {
      const entries = JSON.parse(localStorage.getItem(savedKey));
      if (Array.isArray(entries)) for (const entry of entries) {
        if (typeof entry?.link !== "string" || typeof entry.title !== "string" ||
            typeof entry.source !== "string" || !Number.isFinite(Date.parse(entry.date))) continue;
        try {
          if (new URL(entry.link).protocol !== "https:") continue;
        } catch { continue; }
        library.set(entry.link, entry);
      }
    } catch {}
    const saved = document.createElement("button");
    saved.type = "button";
    saved.className = "news-saved";
    saved.title = label("Збережені новини", "Saved stories");
    saved.setAttribute("aria-label", saved.title);
    saved.setAttribute("aria-haspopup", "dialog");
    saved.innerHTML = bookmark;
    modeBar.append(saved);
    const shelf = document.createElement("dialog");
    shelf.className = "news-library";
    shelf.setAttribute("aria-label", saved.title);
    const head = document.createElement("header");
    const heading = document.createElement("h2");
    heading.textContent = saved.title;
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", label("Закрити", "Close"));
    close.onclick = () => shelf.close();
    head.append(heading, close);
    const tray = document.createElement("div");
    shelf.append(head, tray);
    root.append(shelf);
    saved.onclick = () => {
      renderSaved();
      shelf.showModal();
      shelf.scrollTop = 0;
    };
    function renderSaved() {
      tray.replaceChildren();
      if (!library.size) {
        const empty = document.createElement("p");
        empty.textContent = label("Торкніться закладки на новині, щоб зберегти її на цьому пристрої.",
          "Tap the bookmark on a story to save it on this device.");
        tray.append(empty);
      }
      for (const entry of [...library.values()].reverse()) {
        const row = document.createElement("div");
        const link = linkTo(entry.link, entry.title);
        const caption = document.createElement("small");
        caption.textContent = entry.source + " · " + calendar.format(new Date(entry.date));
        link.prepend(caption);
        row.append(link, saveButton(entry));
        tray.append(row);
      }
    }
    function saveButton(item) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "news-save";
      button.innerHTML = bookmark;
      button.title = label("Зберегти новину", "Save story");
      button.setAttribute("aria-label", button.title + " · " + item.title);
      button.setAttribute("aria-pressed", String(library.has(item.link)));
      button.onclick = () => {
        const {link, title, source, date} = item;
        const remove = library.has(link);
        if (remove) library.delete(link);
        else library.set(link, {link, title, source, date});
        try {
          localStorage.setItem(savedKey, JSON.stringify([...library.values()]));
        } catch {
          if (remove) library.set(link, {link, title, source, date});
          else library.delete(link);
          showToast(label("Не вдалося змінити закладки", "Could not update bookmarks"), "error");
          return;
        }
        for (const other of list.querySelectorAll(".news-save")) {
          if (other.closest(".news-card").querySelector(".news-story").getAttribute("href") === link)
            other.setAttribute("aria-pressed", String(!remove));
        }
        if (shelf.open) {
          const row = button.parentElement;
          const next = row.nextElementSibling || row.previousElementSibling;
          row.remove();
          if (!library.size) renderSaved();
          (next?.querySelector("button") || close).focus();
        } else {
          showToast(remove ? label("Закладку видалено", "Bookmark removed") :
            label("Новину збережено на цьому пристрої", "Story saved on this device"));
        }
      };
      return button;
    }
    const topics = [...modeBar.querySelectorAll("button[data-topic]")];
    const requested = new URL(location.href).searchParams.get("topic");
    let topic = topics.some(b => b.dataset.topic === requested) ? requested : "all";
    let playing;
    const linkTo = (href, title) => {
      const a = document.createElement("a");
      a.href = href;
      a.target = "_blank";
      a.rel = "external noopener noreferrer";
      a.textContent = title;
      return a;
    };
    function filter() {
      for (const b of topics) b.setAttribute("aria-pressed",String(b.dataset.topic === topic));
      let count = 0;
      let lastDay;
      for (const row of list.children) {
        const chosen = favorites.has(row.dataset.source);
        row.querySelector(".news-follow").setAttribute("aria-pressed", String(chosen));
        row.hidden = topic === "full" ? !row.hasAttribute("data-full") :
          topic === "channels" ? !chosen :
          topic === "video" && !row.hasAttribute("data-video");
        if (row.hidden) continue;
        const day = row.querySelector(".news-day");
        day.hidden = day.dateTime === lastDay;
        lastDay = day.dateTime;
        count++;
      }
      if (list.children.length) {
        state.hidden = count !== 0;
        if (!count) state.textContent = topic === "channels" ?
          label("В обраних каналах поки немає новин", "No recent news from your favorite channels") : topic === "video" ?
          label("Відеоновин поки немає", "No video news yet") :
          label("Повні тексти ще не надійшли", "Full stories haven’t arrived yet");
      }
    }
    function setTopic(value) {
      topic = value;
      playing?.();
      const url = new URL(location.href);
      if (topic === "all") url.searchParams.delete("topic");
      else url.searchParams.set("topic",topic);
      history.replaceState(history.state, "", url.href);
      filter();
    }
    topics.forEach(b => b.addEventListener("click", () => {
      if (b.dataset.topic === topic) return;
      if (b === channels && !favorites.size) {
        showToast(label("Позначте зірочкою канал, щоб бачити його тут", "Star a channel to see it here"));
        return;
      }
      setTopic(b.dataset.topic);
    }));
    if (topic === "channels" && !favorites.size) setTopic("all");
    else filter();

    function followButton(source) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "news-follow";
      button.title = label("Обраний канал", "Favorite channel") + " · " + source;
      button.setAttribute("aria-label", button.title);
      button.innerHTML = star;
      button.onclick = () => {
        if (favorites.has(source)) favorites.delete(source);
        else favorites.add(source);
        try {
          localStorage.setItem(preferenceKey, JSON.stringify([...favorites]));
        } catch {
          showToast(label("Зміни діятимуть до перезавантаження", "Changes will last until reload"));
        }
        if (topic === "channels" && !favorites.size) {
          setTopic("all");
          button.scrollIntoView({block:"nearest"});
          return;
        }
        if (topic === "channels" && list.querySelector("iframe")?.closest("article").dataset.source === source)
          playing?.();
        filter();
        if (button.closest("article").hidden) channels.focus({preventScroll:true});
      };
      return button;
    }

    // Share the publisher's URL, never the feed URL or the embedded player.
    let sharing = false;
    function shareButton(item) {
      const share = document.createElement("button");
      share.type = "button";
      share.className = "news-share";
      const native = typeof navigator.share === "function";
      share.title = native ? label("Поділитися новиною", "Share story") :
        label("Скопіювати посилання", "Copy link");
      share.setAttribute("aria-label", share.title + " · " + item.title);
      const path = native ? "M12 3.5v12M7.5 7.5 12 3l4.5 4.5M5 12.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7.5" :
        "M9.5 14.5l5-5M10 7l2-2a5 5 0 0 1 7 7l-2 2M14 17l-2 2a5 5 0 0 1-7-7l2-2";
      share.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
        'stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"><path d="' + path + '"/></svg>';
      share.onclick = async () => {
        if (sharing) return;
        sharing = true;
        try {
          if (native) {
            try {
              await navigator.share({title:item.title, url:item.link});
              return;
            } catch (error) {
              if (error?.name === "AbortError" || error?.name === "InvalidStateError") return;
            }
          }
          try {
            await navigator.clipboard.writeText(item.link);
            showToast(label("Посилання скопійовано", "Link copied"));
          } catch {
            window.prompt(label("Скопіюйте посилання", "Copy link"), item.link);
          }
        } finally {
          sharing = false;
        }
      };
      return share;
    }

    // The external player exists only after a reader explicitly requests it.
    function attachPlayer(article, item, id) {
      const play = document.createElement("button");
      play.type = "button";
      play.className = "news-play";
      play.textContent = label("Дивитися в Orysa","Play here");
      play.setAttribute("aria-expanded","false");
      const close = () => {
        article.querySelector("iframe")?.remove();
        play.textContent = label("Дивитися в Orysa","Play here");
        play.setAttribute("aria-expanded","false");
        playing = null;
      };
      play.onclick = () => {
        if (playing === close) return close();
        playing?.();
        const frame = document.createElement("iframe");
        frame.title = item.title;
        frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
        frame.referrerPolicy = "strict-origin-when-cross-origin";
        frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&playsinline=1&rel=0";
        play.before(frame);
        play.setAttribute("aria-expanded","true");
        play.textContent = label("Закрити відео","Close video");
        playing = close;
      };
      article.append(play);
      if (document.querySelector('meta[name="csrf-token"]')) {
        const invite = document.createElement("button");
        invite.type = "button";
        invite.className = "news-invite";
        invite.textContent = label("Дивитися разом", "Watch together");
        invite.onclick = () => {
          if (window.orysaWatchTogether?.({kind:"youtube",url:item.link,title:item.title})) playing?.();
        };
        article.append(invite);
      }
    }

    function render(items) {
      playing?.();
      const collapsed = new Set([...list.querySelectorAll("details:not([open])")]
        .map(details => details.closest("article").querySelector(".news-story").href));
      const nodes = document.createDocumentFragment();
      for (const item of items) {
        const article = document.createElement("article");
        article.dataset.source = item.source;
        const date = new Date(item.date);
        const day = document.createElement("time");
        day.className = "news-day";
        day.dateTime = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0,10);
        day.textContent = calendar.format(date);
        const card = document.createElement("div");
        card.className = "news-card";
        article.append(day, card);
        const link = linkTo(item.link,"");
        link.className = "news-story";
        const meta = document.createElement("div");
        meta.className = "news-meta";
        const mark = document.createElement("b");
        mark.className = "news-mark";
        mark.setAttribute("aria-hidden", "true");
        const words = item.source.split(" · ")[0].trim().replace(/^@/, "").split(/\s+/);
        mark.textContent = (words.length > 1 ? words[0][0] + words[1][0] : words[0].slice(0,2)).toUpperCase();
        mark.dataset.tone = [...item.source].reduce((n,c) => (n * 31 + c.codePointAt(0)) % 7, 0);
        const source = document.createElement("strong");
        source.textContent = item.source;
        const byline = document.createElement("div");
        byline.className = "news-when";
        const time = document.createElement("time");
        time.dateTime = item.date;
        time.textContent = clock.format(date);
        time.title = day.textContent + " · " + time.textContent;
        byline.append(time);
        meta.append(mark, source, byline);
        if (item.video) {
          article.dataset.video = "";
          const badge = document.createElement("span");
          badge.textContent = label("Відео","Video");
          byline.append(badge);
        }
        const heading = document.createElement("h2");
        heading.lang = item.lang;
        heading.dir = "auto";
        heading.textContent = item.title;
        link.append(meta);
        if (item.image) {
          const image = new Image();
          image.alt = "";
          image.loading = nodes.childElementCount < 2 ? "eager" : "lazy";
          image.decoding = "async";
          image.onerror = () => image.remove();
          image.src = item.image;
          link.append(image);
        }
        link.append(heading);
        card.append(link, followButton(item.source), saveButton(item), shareButton(item));
        const paragraphs = item.body?.length ? item.body : item.summary ? [item.summary] : [];
        if (paragraphs.length) {
          const full = !!item.body?.length;
          const content = document.createElement(full ? "details" : "div");
          content.className = "news-text";
          if (full) {
            article.dataset.full = "";
            content.open = !collapsed.has(link.href);
            const title = document.createElement("summary");
            title.textContent = label("Повний текст","Full story");
            const minutes = Math.ceil(paragraphs.join(" ").trim().split(/\s+/).length / 200);
            if (minutes > 1) {
              const duration = document.createElement("span");
              duration.textContent = label("≈ " + minutes + " хв читання", "≈ " + minutes + " min read");
              title.append(duration);
            }
            content.append(title);
          }
          for (const text of paragraphs) {
            const p = document.createElement("p");
            p.lang = item.lang;
            p.dir = "auto";
            p.textContent = text;
            content.append(p);
          }
          if (item.license === "CC BY 4.0") {
            const credit = document.createElement("small");
            if (item.author && item.author !== item.source) credit.append(item.author + " · ");
            credit.append(label("Текст із RSS · форматування змінено · ","RSS text · formatting adapted · "),
              linkTo("https://creativecommons.org/licenses/by/4.0/",item.license));
            content.append(credit);
          }
          card.append(content);
          if (!full) {
            const more = linkTo(item.link,label("Читати в джерелі","Read at source"));
            more.className = "news-original";
            card.append(more);
          }
        }
        const video = /^https:\/\/www\.youtube\.com\/watch\?v=([A-Za-z0-9_-]{11})$/.exec(item.link);
        if (item.video && video) attachPlayer(card,item,video[1]);
        nodes.append(article);
      }
      list.replaceChildren(nodes);
      signature = JSON.stringify(items);
      next = null;
      update.hidden = true;
      filter();
    }
    function schedule(ms) {
      clearTimeout(timer);
      due = Date.now() + ms;
      if (root.isConnected && !document.hidden && !away) timer = setTimeout(refresh, ms);
    }
    let coldRetries = 0;
    function receive(data) {
      const {pending, retryAfter} = data;
      const seen = new Set();
      const items = data.items.filter(item => {
        if (typeof item?.source !== "string" || !item.source.trim() || !item.link ||
            !Number.isFinite(Date.parse(item.date)) || seen.has(item.link)) return false;
        seen.add(item.link);
        return true;
      }).sort((a,b) => Date.parse(b.date) - Date.parse(a.date));
      // While sources are still loading, keep a complete edition on screen.
      if (items.length && !(pending && signature && state.hidden)) {
        if (JSON.stringify(items) !== signature) {
          if (!signature || (!playing && !sharing && !list.querySelector("details:not([open])") &&
              (!state.hidden || (!pending && scrollY < 48)) && !list.contains(document.activeElement))) render(items);
          else { next = items; button(); }
        } else {
          next = null;
          update.hidden = true;
        }
      } else if (!signature) {
        state.hidden = false;
        state.textContent = pending ? label("Завантажуємо новини…", "Loading news…") :
          label("Новини тимчасово недоступні.", "News is temporarily unavailable.");
        if (!pending) button();
      }
      // Only accelerate the first two checks on a cold server. Once there
      // is an edition to read, respect the normal refresh interval.
      const cold = !signature && pending && coldRetries < 2;
      root.classList.toggle("news-wait", Boolean(!signature && pending));
      schedule(cold ? 800 * ++coldRetries : 1000 * Math.min(1800, Math.max(3, retryAfter || (pending ? 5 : 60))));
    }
    async function refresh() {
      if (request || away || document.hidden || !root.isConnected) return;
      const controller = request = new AbortController();
      const limit = setTimeout(() => controller.abort(), 10000);
      try {
        const r = await fetch("/api/discovery", {signal:controller.signal, cache:"no-store"});
        if (!r.ok) throw Error("news");
        const data = await r.json();
        if (root.isConnected && controller === request) receive(data);
      } catch {
        if (controller === request) receive({items:[],retryAfter:60});
      } finally {
        clearTimeout(limit);
        if (controller === request) request = null;
      }
    }
    update.onclick = () => {
      if (next) {
        render(next);
        window.scrollTo({top:0,behavior:"instant"});
        list.querySelector("article:not([hidden]) a")?.focus({preventScroll:true});
      } else {
        update.hidden = true;
        state.textContent = label("Завантажуємо новини…", "Loading news…");
        refresh();
      }
    };
    const resume = () => schedule(Math.max(0, due - Date.now()));
    document.addEventListener("visibilitychange", () => document.hidden ? clearTimeout(timer) : resume());
    window.addEventListener("online", refresh);
    window.addEventListener("pagehide", () => {
      away = true;
      playing?.();
      clearTimeout(timer);
      request?.abort();
      request = null;
    });
    window.addEventListener("pageshow", () => { away = false; resume(); });
    receive(JSON.parse(root.dataset.edition));
    delete root.dataset.edition;
  }
})();
