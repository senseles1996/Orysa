// Public video sources stay separate from member posts and live-room counts.
// Only a user gesture can create a player. Never execute feed-supplied markup.
(() => {
  const root = document.querySelector("[data-channel-list]");
  const live = document.querySelector(".broadcast-list");
  if (!root && !live) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const button = (cls, text) => {
    const el = make("button", cls, text);
    el.type = "button";
    return el;
  };
  const topics = {
    all:t("Усі","All"), uk:t("Українською","Ukrainian"),
    nature:t("Природа","Nature"), science:t("Наука","Science"),
    music:t("Музика","Music"), culture:t("Культура","Culture"), world:t("Світ","World")
  };
  const dialog = make("dialog", "channel-dialog");
  const head = make("div", "channel-head");
  const source = make("strong", "channel-name");
  const close = button("channel-close", "×");
  close.setAttribute("aria-label", t("Закрити плеєр", "Close player"));
  const screen = make("div", "channel-screen");
  const title = make("h2", "channel-title");
  title.id = "channel-title";
  const footer = make("div", "channel-foot");
  const external = make("a", "channel-link");
  external.target = "_blank";
  external.rel = "external noopener noreferrer";
  const next = button("channel-next", t("Далі →", "Next →"));
  head.append(source, close);
  footer.append(external);
  if (!live) {
    const together = button("channel-together", t("Разом", "Together"));
    together.setAttribute("aria-label", t("Дивитися разом", "Watch together"));
    together.onclick = async () => {
      if (!selected || together.disabled) return;
      const item = selected;
      together.disabled = true;
      try {
        const accepted = await window.orysaWatchTogether?.({kind:"youtube", url:item.link, title:item.title});
        if (accepted && selected === item) dialog.close();
      } finally {
        together.disabled = false;
      }
    };
    footer.append(together);
    external.setAttribute("aria-label", t("Відкрити на YouTube", "Open on YouTube"));
    next.setAttribute("aria-label", t("Далі", "Next"));
    next.replaceChildren(make("span", "channel-text", next.textContent));
  }
  footer.append(next);
  dialog.setAttribute("aria-labelledby", title.id);
  dialog.append(head, screen, title, footer);
  document.body.append(dialog);
  let selected, items = [], topic = "all";
  let mood = new URLSearchParams(location.search).get("mood");
  const defaults = {calm:"nature", energy:"music", curious:"science", inspired:"culture"};
  let secondary = "";
  function current() {
    const matches = items.filter(c => topic === "all" || (topic === "uk" ? c.lang === "uk" : c.topic === topic));
    if (live || !Object.hasOwn(defaults, mood)) return matches;
    // Keep the original editorial order for ties. Topic filters always win.
    const score = (item, key) => (item.moods?.includes(key) ? 2 : 0) + Number(item.topic === defaults[key]);
    const ordered = key => [...matches].sort((a,b) => score(b,key) - score(a,key));
    const first = ordered(mood);
    if (!secondary) return first;
    const queues = [first, ordered(secondary)].map((rows,i) =>
      rows.filter(item => score(item, i ? secondary : mood)).reverse());
    const used = new Set();
    while (queues[0].length || queues[1].length) {
      for (const queue of queues) {
        while (queue.length && used.has(queue.at(-1))) queue.pop();
        if (queue.length) used.add(queue.pop());
      }
    }
    return [...used, ...matches.filter(item => !used.has(item))];
  }
  function openPlayer() {
    if (!dialog.showModal || innerWidth < 224 || innerHeight < 245) return false;
    try {
      dialog.showModal();
      // Some embedded browsers expose showModal but never paint the sheet.
      const box = dialog.getBoundingClientRect();
      const style = getComputedStyle(dialog);
      const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
      if (dialog.open && box.width && box.height && style.visibility === "visible" &&
          style.opacity !== "0" && dialog.contains(hit)) return true;
    } catch { /* Leave the original channel link usable. */ }
    if (dialog.open) dialog.close();
    return false;
  }
  function play(item) {
    selected = item;
    title.textContent = item.title;
    source.textContent = item.source;
    external.href = item.link;
    external.textContent = live ? t("Ефір на каналі ↗","Channel live ↗") : "YouTube ↗";
    if (!live) external.replaceChildren(make("span", "channel-text", external.textContent));
    next.hidden = current().length < 2;
    if (dialog.open) dialog.scrollTop = 0;
    else if (!openPlayer()) {
      if (!live) location.assign(item.link);
      return false;
    }
    const frame = document.createElement("iframe");
    frame.title = item.title;
    frame.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    frame.allowFullscreen = true;
    frame.referrerPolicy = "strict-origin-when-cross-origin";
    const url = new URL("https://www.youtube-nocookie.com/embed/" + (item.channel ? "live_stream" : item.id));
    if (item.channel) url.searchParams.set("channel", item.channel);
    url.searchParams.set("playsinline", "1");
    url.searchParams.set("autoplay", "1");
    frame.src = url.href;
    screen.replaceChildren(frame);
    return true;
  }
  next.onclick = () => {
    const list = current();
    if (list.length) play(list[(list.indexOf(selected) + 1) % list.length]);
  };
  close.onclick = () => dialog.close();
  dialog.addEventListener("click", e => {
    if (e.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
  });
  dialog.addEventListener("close", () => {
    if (!dialog.open) screen.replaceChildren();
  });
  window.addEventListener("pagehide", () => { screen.replaceChildren(); dialog.close?.(); });

  if (live) {
    // Channel endpoints resolve rotating broadcasts at the moment of play.
    // Multiple simultaneous feeds need a specific camera ID. In either case
    // keep the broadcaster's current live page available if a stream ends.
    const stations = [
      [t("Суспільне Новини", "Suspilne News"), t("Події в Україні","Ukraine today"), "SuspilneNews", "UCPY6gj8G7dqwPxg9KwHrj5Q"],
      ["NASA", t("З орбіти МКС", "From the ISS"), "NASA", null, "-7rurBIgjgw"],
      ["Monterey Bay Aquarium", t("Камера пінгвінів", "Penguin cam"), "MontereyBayAquarium", null, "QWGYS9IOqYc"],
      ["DW News", t("Світові новини", "World news"), "dwnews", "UCknLrEdhRCp1aegoMqRaCZg"],
      ["France 24", t("Новини з Парижа", "News from Paris"), "France24_en", "UCQfwfsi5VrQ8yKZ-UWmAEFg"],
      ["Euronews", t("Європа сьогодні", "Europe today"), "euronews", "UCSrZ3UV4jOidv8ppoVuvW9Q"]
    ];
    for (const [name, label, handle, channel, id] of stations) {
      const item = {title:label, source:name + " · YouTube", channel, id, link:"https://www.youtube.com/@" + handle + "/live"};
      items.push(item);
      const tile = make("a", "broadcast");
      tile.href = item.link;
      tile.target = "_blank";
      tile.rel = "external noopener noreferrer";
      const wave = make("span", "broadcast-wave");
      wave.setAttribute("aria-hidden", "true");
      for (let i=0; i<9; i++) wave.append(document.createElement("i"));
      tile.append(wave, make("strong","",name), make("small","",label));
      tile.onclick = event => {
        if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
            event.shiftKey || event.altKey) return;
        // Native iOS accepts a tapped external link, not a scripted redirect.
        if (play(item)) event.preventDefault();
      };
      live.append(tile);
    }
    return;
  }

  const filters = root.querySelector(".channel-topics");
  const list = root.querySelector(".channel-cards");
  const notice = root.querySelector(".channel-status");
  const retry = root.querySelector(".channel-retry");
  const dates = new Intl.DateTimeFormat(uk ? "uk-UA" : "en", {day:"numeric",month:"short"});
  let pending = false, staged = null;
  function draw() {
    const visible = current();
    list.replaceChildren();
    for (const item of visible) {
      const card = button("channel-card");
      const cover = make("span", "channel-cover");
      // Covers load only in this opt-in tab. The browser sends no page URL.
      if (!navigator.connection?.saveData) {
        const image = new Image();
        image.alt = "";
        image.loading = "lazy";
        image.decoding = "async";
        image.referrerPolicy = "no-referrer";
        const coverUrl = "https://i.ytimg.com/vi/" + item.id + "/";
        image.onerror = () => {
          if (image.src.endsWith("/hqdefault.jpg")) image.src = coverUrl + "mqdefault.jpg";
          else image.remove();
        };
        image.src = coverUrl + "hqdefault.jpg";
        cover.append(image);
      }
      const details = make("span", "channel-details");
      const meta = make("span", "channel-meta", item.source);
      const line = make("span", "channel-line", topics[item.topic] + " · " + dates.format(item.date));
      details.append(meta, make("strong","",item.title), line);
      card.append(cover, details);
      card.onclick = () => play(item);
      list.append(card);
    }
    notice.textContent = visible.length ? "" : pending ? t("Завантажуємо відео…","Loading videos…") :
      t("Поки немає нових відео. Спробуй іншу тему.","No recent videos here. Try another topic.");
    for (const chip of filters.querySelectorAll(".channel-chip[data-topic]")) chip.setAttribute("aria-pressed", String(chip.dataset.topic === topic));
  }
  for (const [key, name] of Object.entries(topics)) {
    const chip = button("channel-chip",name);
    chip.dataset.topic = key;
    chip.setAttribute("aria-pressed", String(key === topic));
    chip.onclick = () => {
      if (key === topic) return;
      topic = key;
      chip.scrollIntoView({block:"nearest",inline:"nearest"});
      if (staged) apply();
      else draw();
      root.scrollTop = 0;
    };
    filters.append(chip);
  }
  // Temporary mix for this local queue only. Never change the member feed.
  const mix = make("select", "channel-chip channel-mix");
  mix.setAttribute("aria-label", t("Другий настрій", "Second mood"));
  const labels = {calm:t("Спокій","Calm"), energy:t("Драйв","Energy"),
    curious:t("Цікавість","Curiosity"), inspired:t("Натхнення","Inspiration")};
  function resetMix() {
    secondary = "";
    mix.remove();
    if (!Object.hasOwn(defaults, mood)) return;
    mix.replaceChildren(new Option(t("+ Настрій", "+ Mood"), ""));
    for (const [key,label] of Object.entries(labels)) {
      if (key !== mood) mix.add(new Option("+ " + label, key));
    }
    const opener = filters.querySelector(".mood-open");
    if (opener) opener.after(mix);
    else filters.prepend(mix);
  }
  mix.onchange = () => {
    secondary = mix.value;
    draw();
    root.scrollTop = 0;
  };
  resetMix();
  document.addEventListener("orysa:channel-mood", () => {
    mood = new URLSearchParams(location.search).get("mood");
    resetMix();
    draw();
    root.scrollTop = 0;
  });
  const fresh = button("channel-fresh", t("Оновити добірку ↑", "Refresh videos ↑"));
  fresh.hidden = true;
  filters.after(fresh);
  function apply() {
    items = staged;
    staged = null;
    fresh.hidden = true;
    draw();
  }
  fresh.onclick = () => { apply(); root.scrollTop = 0; filters.querySelector('[aria-pressed=true]').focus(); };
  let timer, request, paused = false, failures = 0;
  const active = () => !paused && !document.hidden && navigator.onLine !== false;
  const schedule = ms => {
    clearTimeout(timer);
    if (active() && !request) timer = setTimeout(load, ms);
  };
  async function load() {
    if (!active() || request) return;
    const controller = request = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    let wait = 30000;
    retry.hidden = true;
    try {
      const response = await fetch("/api/discovery?videos=1", {signal:controller.signal,cache:"no-store"});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (request !== controller || !active()) return;
      const unique = new Set();
      const cards = [];
      for (const item of data.items) {
        const id = /^https:\/\/www\.youtube\.com\/watch\?v=([\w-]{11})$/.exec(item.link)?.[1];
        const date = Date.parse(item.date);
        if (!id || unique.has(id) || !Number.isFinite(date) || !Object.hasOwn(topics, item.topic)) continue;
        cards.push({...item, date, id});
        unique.add(id);
      }
      pending = data.pending === true;
      wait = Math.min(1800, Math.max(3, Number(data.retryAfter) || 60))*1000;
      // A cold cache after a server restart can briefly be empty or
      // incomplete. Keep a usable edition until all publishers respond.
      if (items.length && pending && cards.length < items.length) return;
      if (!cards.length && !pending) throw Error();
      failures = 0;
      if (items.map(c=>c.id).join() !== cards.map(c=>c.id).join()) {
        staged = cards;
        if (!items.length || (!dialog.open && root.scrollTop < 20 && !list.contains(document.activeElement))) apply();
        else fresh.hidden = false;
      } else {
        staged = null;
        fresh.hidden = true;
        if (!current().length) draw();
      }
      if (current().length) notice.textContent = "";
    } catch {
      if (request !== controller) return;
      wait = Math.min(300000, 15000 * 2**Math.min(failures++, 5));
      notice.textContent = t("Не вдалося оновити відео.","Could not refresh videos.");
      retry.hidden = false;
    } finally {
      clearTimeout(timeout);
      if (request === controller) { request = null; schedule(wait); }
    }
  }
  function pause() {
    clearTimeout(timer);
    request?.abort();
    request = null;
    if (!navigator.onLine) notice.textContent = t("Немає мережі","Offline");
  }
  window.addEventListener("pagehide", () => { paused = true; pause(); });
  window.addEventListener("pageshow", event => { paused = false; if (event.persisted) schedule(0); });
  window.addEventListener("offline", pause);
  window.addEventListener("online", () => schedule(0));
  document.addEventListener("visibilitychange", () => document.hidden ? pause() : schedule(0));
  retry.onclick = () => schedule(0);
  if (active()) load(); else pause();
})();
