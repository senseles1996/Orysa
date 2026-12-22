// The signed-in home page keeps its native form, draft values and privacy checks.
(() => {
  const home = document.querySelector("main > .home-filters");
  const editor = document.querySelector(".feed-actions details.composer");
  if (!home || !editor || location.pathname !== "/") return;
  const uk = document.documentElement.lang === "uk";
  const localCopy = uk || document.documentElement.lang === "en";
  const label = (ua, en) => uk ? ua : en;
  const main = home.parentElement;
  // A sideways stroke on the mode strip switches feeds. Leave screen edges
  // to iOS, overflow to native scrolling and all media gestures untouched.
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
    if (editor.open || hasDraft() || main.querySelector(".comment-form input[name=body]:not(:placeholder-shown)")) return;
    const forward = getComputedStyle(home).direction === "rtl" ? 1 : -1;
    modes[active + Math.sign(dx) * forward]?.click();
  }, {passive:false});

  function feedBounds() {
    const viewport = window.visualViewport;
    const bar = document.querySelector(".topbar")?.getBoundingClientRect();
    const dock = document.querySelector("nav.bottom-nav")?.getBoundingClientRect();
    const top = Math.max(viewport?.offsetTop || 0, bar?.bottom || 0);
    const end = viewport ? viewport.offsetTop + viewport.height : innerHeight;
    const bottom = Math.min(end, dock?.top > innerHeight / 2 ? dock.top : innerHeight);
    return {top, bottom};
  }
  // Place the native menus on the side with room, also on short text posts.
  let openMenu;
  function placeMenu() {
    if (!openMenu?.open) return;
    const box = openMenu.querySelector("summary").getBoundingClientRect();
    const {top,bottom} = feedBounds();
    const above = box.top - top;
    const below = bottom - box.bottom;
    openMenu.classList.toggle("feed-below", below > above);
    openMenu.style.setProperty("--menu-height", Math.max(88, Math.max(above, below) - 16) + "px");
  }
  main.addEventListener("toggle", event => {
    const menu = event.target;
    if (!menu.matches(".post-actions > :is(.reaction-menu,.share-menu)")) return;
    if (menu.open) {
      if (openMenu && openMenu !== menu) openMenu.open = false;
      openMenu = menu;
      placeMenu();
    } else if (openMenu === menu) openMenu = null;
  }, true);
  window.addEventListener("resize", placeMenu);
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
  const hasDraft = () => body.value.trim() || upload.files.length || field("poll_question").value.trim();
  const isVideo = () => {
    const file = upload.files?.[0];
    return Boolean(file && (file.type.startsWith("video/") || /\.(mp4|webm)$/i.test(file.name)));
  };
  if (uk) {
    home.setAttribute("aria-label", "Режим стрічки");
    home.querySelector('[href="/?feed=following"]').textContent = "Підписки";
    home.querySelector('[href="/?feed=all"]').textContent = "Нові";
    const live = main.querySelector('.home-links a[href="/live"]');
    if (live) live.lastChild.textContent = "Наживо";
  }
  const sections = main.querySelector(".feed-sections");
  sections.textContent = label("Ще", "More");
  sections.setAttribute("aria-label", label("Ще — студія та ефіри", "More — studio and live"));
  // Give posts a continuous first run before suggesting people or trends.
  const posts = main.querySelectorAll(":scope > article.post");
  if (posts.length > 1) {
    const extras = main.querySelectorAll(":scope > .hero-people, :scope > .h-rail-wrap");
    posts[Math.min(3, posts.length - 1)].after(...extras);
  }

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

  const params = new URLSearchParams(location.search);
  if (params.get("feed") === "following" || Number(params.get("page") || 1) !== 1) return;
  const collection = [
    ["world-loft", "Світло на стіні", "Злови тінь від вікна. Торкнись найсвітлішої ділянки в камері й трохи затемни кадр. Що залишиться в силуеті?",
      "Window light", "Find a window shadow. Tap the brightest spot in your camera and lower the exposure a little. What stays in silhouette?"],
    ["miso-aurora", "Колір сьогоднішнього вечора", "Обери один відтінок і знайди його тричі за вечір. Покажи найменш очікувану знахідку.",
      "Tonight’s color", "Pick one color and find it three times tonight. Share the most unexpected match."],
    ["penthouse", "Місто без назви", "Покажи місто через відображення у склі. Залиш за кадром вивіски й адреси. Чи впізнають його друзі?",
      "A city without a name", "Show a city reflected in glass. Leave signs and addresses out of frame. Will your friends recognize it?"],
    ["miso-moon", "Пісня з минулого", "Яка пісня миттєво повертає тебе в конкретний день? Опиши цей день одним реченням.",
      "A song from the past", "Which song brings back a particular day? Tell the story of that day in one sentence."],
    ["miso-lagoon", "П’ять секунд тиші", "Зніми коротке відео без музики. Залиш у ньому тільки звук води, вітру або кроків.",
      "Five quiet seconds", "Film a short clip without music. Keep just the sound of water, wind or footsteps."],
    ["miso-amber", "На рівні очей", "Спробуй зняти улюбленця з висоти його очей. Залиш трохи простору там, куди він дивиться.",
      "At eye level", "Photograph a pet at its eye level. Leave a little space in the direction it’s looking."],
    ["miso-nebula", "Лист у майбутнє", "Яку дрібницю з цього тижня хочеш запам’ятати через рік? Напиши собі кілька слів.",
      "A note to the future", "Which small detail from this week do you want to remember a year from now? Write yourself a note."]
  ];
  const now = new Date();
  const day = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / 86400000;
  const rail = document.createElement("section");
  rail.className = "orysa-editions";
  rail.setAttribute("aria-label", label("Добірка Orysa", "Orysa picks"));
  const count = posts.length < 3 ? 3 : 1;
  for (let n = 0; n < count; n++) {
    const offset = params.get("feed") === "all" ? 3 : 0;
    const [asset, uaTitle, uaText, enTitle, enText] = collection[(day + offset + n) % collection.length];
    const card = document.createElement("article");
    const art = new Image();
    art.alt = "";
    art.loading = "lazy";
    art.onerror = () => art.remove();
    art.src = "/static/" + asset + ".webp";
    const tag = document.createElement("small");
    tag.textContent = label("Orysa  ·  Ідея дня", "Orysa  ·  Daily idea") + (count > 1 ? "   " + (n+1) + "/" + count : "");
    const title = document.createElement("h2");
    title.textContent = label(uaTitle, enTitle);
    const copy = document.createElement("p");
    copy.textContent = label(uaText, enText);
    const respond = document.createElement("button");
    respond.type = "button";
    respond.textContent = label("Створити допис", "Create post") + "  ↗";
    respond.onclick = () => {
      if (!hasDraft() && !body.value) {
        body.value = title.textContent + " — ";
        body.dispatchEvent(new Event("input", {bubbles:true}));
      }
      editor.open = true;
      editor.scrollIntoView({block:"start"});
      body.focus({preventScroll:true});
    };
    card.append(art, tag, title, copy, respond);
    rail.append(card);
  }
  if (posts.length) posts[Math.min(2, posts.length - 1)].after(rail);
  else {
    (main.querySelector(":scope > .stories-row") || home).after(rail);
    const empty = main.querySelector(":scope > .empty-state");
    if (empty) empty.remove();
  }

  // First-party features. No player or third-party request until the reader
  // chooses a clip or leaves for the original publisher.
  const make = (tag, text) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    return node;
  };
  const features = [
    ["sofia-feed", "wardrobe-ss27", "Силует у русі", "Silhouette in motion"],
    ["miso-aurora", "miso-aurora", "Місо під полярним сяйвом", "Miso under the aurora"],
    ["miso-lantern", "miso-lantern", "Місо й вечірні вогні", "Miso at dusk"]
  ];
  const shots = [
    ["arrival-wide", "На порозі нового світу", "A new world awaits"],
    ["wardrobe-collection", "Деталі колекції", "Collection details"],
    ["penthouse", "Після заходу сонця", "After sunset"],
    ["world-loft", "Світло великого міста", "City lights"]
  ];
  const feature = make("section"), digest = make("section");
  feature.className = "edition-studio";
  digest.className = "edition-news";
  digest.hidden = true;
  const offset = params.get("feed") === "all" ? 1 : 0;
  const position = () => {
    const d = new Date();
    return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours()) / 21600000) + offset;
  };
  let shown = -1;
  function curate() {
    const slot = position();
    const playing = feature.querySelector("video");
    if (slot === shown || (playing && (!playing.paused || document.pictureInPictureElement === playing)) ||
        feature.contains(document.activeElement)) return;
    shown = slot;
    const [clip, poster, ua, en] = features[slot % features.length];
    const [photo, titleUa, titleEn] = shots[slot % shots.length];
    const img = new Image();
    img.loading = "lazy";
    img.src = "/static/" + photo + ".webp";
    img.alt = label(titleUa,titleEn);
    const movie = make("video");
    movie.controls = true;
    movie.playsInline = true;
    movie.preload = "none";
    movie.poster = "/static/" + poster + ".webp";
    movie.src = "/static/" + clip + ".mp4";
    movie.setAttribute("aria-label", label(ua,en));
    const piece = (media, kind, title) => {
      const figure = make("figure");
      const cap = make("figcaption");
      cap.append(make("small", "Orysa Studio  ·  " + kind), make("strong", title));
      figure.append(media, cap);
      return figure;
    };
    feature.replaceChildren(piece(img,label("Фото","Photo"),img.alt),piece(movie,label("Відео","Video"),label(ua,en)));
  }
  curate();
  if (posts.length > 3) posts[Math.min(5, posts.length-1)].after(feature);
  else rail.after(feature);
  feature.after(digest);
  let fetching, due = 0, revision = "";
  async function refreshDigest() {
    if (!main.isConnected || document.hidden) return;
    curate();
    if (fetching || Date.now() < due || digest.contains(document.activeElement)) return;
    const task = fetching = new AbortController();
    const limit = setTimeout(() => task.abort(), 7000);
    due = Date.now() + 180000;
    try {
      const response = await fetch("/api/news-digest", {signal:task.signal,cache:"no-store"});
      if (!response.ok) return;
      const data = await response.json();
      if (!main.isConnected || task.signal.aborted) return;
      due = Date.now() + (data.refreshing ? 12000 : 900000);
      const key = JSON.stringify(data.items);
      if (revision === key || digest.contains(document.activeElement)) return;
      revision = key;
      const list = make("div");
      for (const item of data.items.slice(0,3)) {
        const a = make("a");
        a.href = item.url;
        a.rel = "external noopener noreferrer";
        a.target = "_blank";
        const date = new Date(item.published*1000);
        const stamp = date.toLocaleDateString(document.documentElement.lang || "uk", {day:"numeric", month:"short"});
        const title = make("strong",item.title);
        title.lang = "en";
        a.append(make("small", item.source + "  ·  " + stamp + "  ↗"), title);
        list.append(a);
      }
      digest.replaceChildren(make("h2", label("Новини космосу","Space news")), list);
      digest.hidden = !list.children.length;
    } catch { /* Keep the previous headlines on a brief outage. */ }
    finally { clearTimeout(limit); if (fetching === task) fetching = null; }
  }
  refreshDigest();
  const clock = setInterval(refreshDigest, 15000);
  document.addEventListener("visibilitychange", refreshDigest);
  window.addEventListener("pageshow", refreshDigest);
  window.addEventListener("pagehide", event => {
    fetching?.abort();
    if (!event.persisted) clearInterval(clock);
  });
})();
