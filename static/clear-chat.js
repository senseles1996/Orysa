/* Keep the live inbox's buttons, status announcements and filtering intact.
   Never copy message text into search URLs or another account's storage. */
(() => {
  const main = document.querySelector("main.chat-inbox");
  if (!main) return;
  const head = main.querySelector(".screen-head");
  const invite = main.querySelector(".invite-friend");
  const search = main.querySelector(".chat-search");
  const field = search?.querySelector('input[type="search"]');
  const compose = head?.querySelector(".chat-start");
  if (!compose || !field || !invite) return;
  const uk = document.documentElement.lang === "uk";
  const label = document.querySelector('.bottom-nav a[href="/messages"] > span:not(.bn-icon)');
  if (label?.textContent.trim()) head.querySelector("h1").textContent = label.textContent.trim();
  // Reuse the actual invite trigger, including its dialog and return focus.
  invite.title = invite.getAttribute("aria-label");
  invite.innerHTML = '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="9" cy="8" r="3.7"/><path d="M2 20c0-8.6 14-8.6 14 0M19 8v6m-3-3h6"/></svg>';
  compose.title = compose.getAttribute("aria-label");
  compose.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 4H6a3 3 0 0 0-3 3v11a3 3 0 0 0 3 3h11a3 3 0 0 0 3-3v-7M9 15l1-4 9-9 3 3-9 9z"/></svg>';
  head.insertBefore(invite, compose);

  const filters = main.querySelector(".inbox-filters");
  filters?.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const buttons = Array.from(filters.querySelectorAll("button"));
    const index = buttons.indexOf(event.target);
    if (index < 0) return;
    const step = document.documentElement.dir === "rtl" ? -1 : 1;
    const target = {ArrowRight:index + step, ArrowLeft:index - step,
      Home:0, End:buttons.length - 1}[event.key];
    if (!Number.isInteger(target)) return;
    event.preventDefault();
    buttons[(target + buttons.length) % buttons.length].focus();
  });

  const empty = main.querySelector(".empty-state");
  if (empty && !main.querySelector(".inbox-groups, a.dialog:not([href='/messages/orysa_assistant'])")) {
    // On first use move the original trigger into the empty state. This
    // keeps one action for starting a chat and one return-focus target.
    const title = empty.querySelector("p");
    const hint = empty.querySelector(".muted");
    const directory = empty.querySelector("a");
    if (title && hint && directory && !field.value) {
      main.classList.add("inbox-first");
      title.textContent = uk ? "Перший чат" : "Your first chat";
      hint.textContent = uk ? "Знайдіть людину за ім’ям або створіть групу." :
        "Look up a name or create a group.";
      compose.classList.remove("btn-icon");
      compose.textContent = uk ? "Почати розмову" : "Start a chat";
      compose.setAttribute("aria-label", compose.textContent);
      compose.title = compose.textContent;
      directory.className = "inbox-directory";
      directory.textContent = uk ? "Переглянути людей" : "Browse people";
      directory.before(compose);
    }
  }
})();

// Conversation controls are specific to personal chats. The history and
// poll renderer both supply the same trusted, sender-bound room links.
(() => {
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  if (!box) return;
  const uk = document.documentElement.lang === "uk";
  const text = (ua, en) => uk ? ua : en;
  const header = document.querySelector(".conversation-head");
  const composer = document.querySelector(".message-form");
  function coverEdges() {
    header.classList.toggle("scroll-cover", scrollY > 0);
    composer.classList.toggle("scroll-cover", box.getBoundingClientRect().bottom >
      composer.getBoundingClientRect().top + 1);
  }
  window.addEventListener("scroll", coverEdges, {passive: true});
  window.addEventListener("resize", coverEdges);
  if (window.ResizeObserver) new ResizeObserver(coverEdges).observe(box);
  coverEdges();
  const presence = document.querySelector(".chat-presence");
  const handle = presence.textContent;
  const tools = document.querySelector(".chat-tools");
  const path = composer.getAttribute("action");
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  let expiry;
  function setOnline(online) {
    clearTimeout(expiry);
    const label = online ? text("онлайн", "online") : handle;
    if (presence.textContent !== label) presence.textContent = label;
    presence.classList.toggle("online", online);
    if (online) expiry = setTimeout(() => setOnline(false), 15000);
  }
  function clearPresence() {
    setOnline(false);
    box.querySelector(".typing")?.remove();
  }
  window.addEventListener("offline", clearPresence);
  window.addEventListener("pagehide", clearPresence);
  document.querySelector(".conversation-head .typing")?.remove();

  function roomCard(link) {
    link.className = "world-invite ready";
    const photo = document.createElement("img");
    photo.src = "/static/chat-world.webp";
    photo.alt = "";
    photo.loading = "lazy";
    const brand = document.createElement("span");
    brand.textContent = "Orysa";
    const title = document.createElement("strong");
    title.textContent = text("Мій світ", "My world");
    const enter = document.createElement("span");
    enter.className = "world-enter";
    enter.textContent = text("Зайти", "Visit");
    link.replaceChildren(photo, brand, title, enter);
  }

  if (profile && tools) {
    const preview = document.createElement("a");
    preview.href = profile + "#world-room";
    roomCard(preview);
    const share = document.createElement("button");
    share.type = "button";
    share.className = "btn btn-primary share-world";
    const notice = document.createElement("span");
    notice.setAttribute("role", "status");
    let uncertain = false;
    function syncShare() {
      share.disabled = !navigator.onLine || share.hasAttribute("aria-busy");
      share.textContent = share.hasAttribute("aria-busy") ? text("Надсилання…", "Sending…") :
        text("Надіслати мій світ", "Send my world");
    }
    share.addEventListener("click", async () => {
      if (share.disabled) return;
      if (uncertain && !await confirmSheet(T.chatResend, T.itemRetry)) return;
      const controller = new AbortController();
      const deadline = setTimeout(() => controller.abort(), 15000);
      share.setAttribute("aria-busy", "true");
      syncShare();
      notice.textContent = "";
      try {
        const result = await postJson(path, {share_world: true}, controller.signal);
        if (!result.ok || !Number.isSafeInteger(result.id)) throw new Error();
        uncertain = false;
        tools.close();
        box.dispatchEvent(new CustomEvent("chatattachment", {detail: result.id}));
      } catch (error) {
        if (!error?.rejected) uncertain = true;
        notice.textContent = uncertain ? T.chatUnconfirmed : error.message;
      } finally {
        clearTimeout(deadline);
        share.removeAttribute("aria-busy");
        syncShare();
      }
    });
    window.addEventListener("online", syncShare);
    window.addEventListener("offline", syncShare);
    syncShare();
    tools.querySelector(".sheet-head").after(preview, share, notice);
  }

  // Keep preload=none. A voice file is requested only after pressing Play.
  // The bars are a progress track. The playhead follows the audio clock.
  let playing;
  function voiceNote(audio) {
    const host = audio.parentElement;
    const play = document.createElement("button");
    play.type = "button";
    play.className = "note-play";
    const track = document.createElement("span");
    track.className = "note-track";
    const slider = document.createElement("input");
    slider.type = "range";
    slider.min = 0;
    slider.max = 1000;
    slider.value = 0;
    slider.setAttribute("aria-label", text("Позиція запису", "Voice message position"));
    track.append(slider);
    const timer = document.createElement("span");
    timer.className = "note-time";
    const duration = () => Number.isFinite(audio.duration) ? audio.duration : Number(audio.dataset.seconds) || 0;
    function clock(seconds) {
      return Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
    }
    function sync() {
      const total = duration(), elapsed = audio.currentTime;
      const fraction = total ? Math.min(1, elapsed / total) : 0;
      const pause = !audio.paused;
      play.classList.toggle("playing", pause);
      play.setAttribute("aria-label", pause ? text("Призупинити", "Pause") : text("Відтворити голосове", "Play voice message"));
      timer.textContent = elapsed && !audio.ended ? clock(elapsed) : total ? clock(total) : "–:––";
      slider.disabled = !audio.readyState || !total;
      slider.value = Math.round(fraction * 1000);
      slider.setAttribute("aria-valuetext", clock(elapsed) + " / " + clock(total));
      track.style.setProperty("--heard", fraction * 100 + "%");
    }
    slider.addEventListener("input", () => {
      audio.currentTime = duration() * slider.valueAsNumber / 1000;
      sync();
    });
    play.addEventListener("click", async () => {
      if (!audio.paused) return audio.pause();
      if (playing && playing !== audio) playing.pause();
      playing = audio;
      try {
        if (audio.error) audio.load();
        await audio.play();
      } catch (error) {
        if (error.name === "AbortError") return;
        // Leave the browser's native recovery controls available.
        host.classList.remove("voice-note");
        audio.controls = true;
        audio.hidden = false;
        host.replaceChildren(audio);
      }
    });
    audio.controls = false;
    audio.hidden = true;
    audio.classList.add("note-media");
    host.className = "voice-note";
    const speed = host.querySelector(".voice-speed");
    host.replaceChildren(audio, play, track, timer);
    if (speed) host.append(speed);
    for (const type of ["timeupdate", "durationchange", "loadedmetadata", "pause", "play", "ended"]) {
      audio.addEventListener(type, sync);
    }
    sync();
  }
  window.addEventListener("pagehide", () => playing?.pause());

  function enhance(readThrough) {
    box.querySelectorAll(".world-invite:not(.ready)").forEach(roomCard);
    box.querySelectorAll("audio[controls]:not(.note-media)").forEach(voiceNote);
    for (const row of box.querySelectorAll(".bubble-row.mine:not(.read)")) {
      const stamp = row.querySelector(".bubble-time");
      let check = stamp.querySelector(".receipt");
      const read = stamp.textContent.includes("✓✓") || (readThrough && Number(row.id.slice(4)) <= readThrough);
      if (!check) {
        if (stamp.lastChild?.nodeType === Node.TEXT_NODE && stamp.lastChild.textContent.includes("✓")) {
          stamp.lastChild.remove();
        }
        check = document.createElement("span");
        check.className = "receipt";
        check.setAttribute("role", "img");
        stamp.append(check);
      }
      if (read) row.classList.add("read");
      check.setAttribute("aria-label", read ? text("Прочитано", "Read") : text("Надіслано", "Sent"));
    }
  }
  enhance();
  box.addEventListener("chatack", () => enhance());
  box.addEventListener("chatupdate", ({detail}) => {
    setOnline(detail.online === true);
    enhance(detail.read_through);
  });
})();

// Combine the existing missed-call filter with local search. No query in URLs.
(() => {
  const history = document.querySelector("main.calls-log .personal-history");
  const filters = history?.querySelector(".inbox-filters");
  const empty = filters?.nextElementSibling;
  if (!filters || empty?.getAttribute("role") !== "status") return;
  const uk = document.documentElement.lang === "uk";
  const original = empty.textContent;
  const normalize = text => text.normalize("NFKC").toLowerCase().trim();
  const entries = Array.from(history.querySelectorAll(".personal-call"), row => {
    const profile = row.querySelector('a[href^="/profile/"]');
    return {row, name:normalize(profile.textContent+" @"+profile.pathname.split("/").pop())};
  });
  const search = document.createElement("input");
  search.type = "search";
  search.autocomplete = "off";
  search.className = "call-search";
  search.placeholder = uk ? "Ім’я або @нікнейм" : "Name or @username";
  search.setAttribute("aria-label", uk ? "Пошук серед останніх дзвінків" : "Search recent calls");
  filters.before(search);
  function apply() {
    const query = normalize(search.value);
    const missed = filters.children[1]?.getAttribute("aria-pressed") === "true";
    let count = 0;
    for (const {row,name} of entries) {
      row.hidden = (missed && !row.classList.contains("call-missed")) || !name.includes(query);
      if (!row.hidden) count++;
    }
    empty.hidden = count > 0;
    empty.textContent = query ? (uk ? "Збігів серед цих дзвінків немає." : "No matches in these calls.") : original;
  }
  search.addEventListener("input",apply);
  filters.addEventListener("click",apply);
  window.addEventListener("pageshow",apply);
  apply();
})();

// Enhance both initial and newly delivered voice notes without fetching audio.
(() => {
  const chat = document.querySelector("main .conversation");
  if (!chat) return;
  const uk = document.documentElement.lang === "uk";
  const selector = '.bubble audio[src^="/voice/"]';
  const rates = [1,1.25,1.5,2];
  const seen = new WeakSet();
  function enhance(audio) {
    if (seen.has(audio)) return;
    seen.add(audio);
    const speed = document.createElement("button");
    speed.type = "button";
    speed.className = "voice-speed";
    function update() {
      speed.textContent = audio.playbackRate+"×";
      speed.setAttribute("aria-label",(uk ? "Змінити швидкість, зараз " : "Change speed, currently ")+speed.textContent);
    }
    speed.addEventListener("click",() => {
      const next = rates.find(value => value > audio.playbackRate) || 1;
      audio.defaultPlaybackRate = audio.playbackRate = next;
      update();
    });
    audio.addEventListener("ratechange",update);
    audio.addEventListener("play",() => {
      if (audio.paused) return;
      for (const other of chat.querySelectorAll(selector)) if (other !== audio && !other.paused) other.pause();
    });
    audio.parentElement.classList.add("voice-note");
    audio.parentElement.append(speed);
    update();
  }
  chat.querySelectorAll(selector).forEach(enhance);
  new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType !== 1) continue;
      if (node.matches(selector)) enhance(node);
      node.querySelectorAll(selector).forEach(enhance);
    }
  }).observe(chat,{subtree:true,childList:true});
})();
