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
  compose.title = compose.getAttribute("aria-label");
  compose.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 4H6a3 3 0 0 0-3 3v11a3 3 0 0 0 3 3h11a3 3 0 0 0 3-3v-7M9 15l1-4 9-9 3 3-9 9z"/></svg>';
  const picker = document.querySelector("dialog.chat-picker");
  if (picker) {
    picker.append(invite);
    invite.addEventListener("click", () => picker.close(), {capture:true});
    document.querySelector("dialog.friend-sheet")?.addEventListener("close", () => {
      if (!picker.open) compose.focus({preventScroll:true});
    });
  }

  // An extra gesture uses the very same server-gated route as the folder.
  // Keep the visible option for keyboard, pointer and assistive users.
  const folder = main.querySelector('.inbox-folder[data-filter="hidden"]');
  const tab = document.querySelector('.bottom-nav a[href="/messages"]');
  if (folder && tab) {
    let hold, origin;
    const cancel = () => { clearTimeout(hold); origin = null; };
    tab.addEventListener("pointerdown", e => {
      cancel();
      if (e.pointerType !== "touch" || !e.isPrimary) return;
      origin = [e.clientX,e.clientY];
      hold = setTimeout(() => {
        cancel();
        location.assign(folder.href);
      }, 550);
    });
    tab.addEventListener("pointermove", e => {
      if (origin && Math.hypot(e.clientX-origin[0], e.clientY-origin[1]) > 9) cancel();
    });
    for (const type of ["pointerup","pointercancel","lostpointercapture"]) tab.addEventListener(type,cancel);
    window.addEventListener("pagehide",cancel);
    tab.addEventListener("contextmenu", e => { if (origin) e.preventDefault(); });
  }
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

  function restoreEmptyState() {
    const empty = main.querySelector(".empty-state");
    if (!empty || empty.hidden || main.querySelector(".secret-list, .inbox-groups, a.dialog")) return;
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
      const icon = compose.firstElementChild;
      const label = compose.title;
      main.addEventListener("orysa:leave-empty", () => {
        compose.classList.add("btn-icon");
        compose.replaceChildren(icon);
        compose.title = label;
        compose.setAttribute("aria-label",label);
        head.append(compose);
        main.classList.remove("inbox-first");
      }, {once:true});
      compose.classList.remove("btn-icon");
      compose.textContent = uk ? "Почати розмову" : "Start a chat";
      compose.setAttribute("aria-label", compose.textContent);
      compose.title = compose.textContent;
      directory.className = "inbox-directory";
      directory.textContent = uk ? "Переглянути людей" : "Browse people";
      directory.before(compose);
    }
  }
  main.addEventListener("orysa:lists-updated", restoreEmptyState);
  restoreEmptyState();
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
  const field = composer.querySelector("#reply-box");
  const presence = document.querySelector(".chat-presence");
  const handle = presence.textContent;
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  let expiry;
  function setOnline(online) {
    clearTimeout(expiry);
    const label = online ? handle + " · " + text("онлайн", "online") : handle;
    if (presence.textContent !== label) presence.textContent = label;
    presence.classList.toggle("online", online);
    if (online) expiry = setTimeout(() => setOnline(false), 15000);
  }
  function clearPresence() {
    setOnline(false);
  }
  window.addEventListener("offline", clearPresence);
  window.addEventListener("pagehide", clearPresence);


  function roomCard(link) {
    link.className = "world-invite ready";
    const photo = document.createElement("img");
    photo.src = "/static/chat-world.webp";
    photo.alt = "";
    photo.loading = "lazy";
    const title = document.createElement("strong");
    title.textContent = text("Мій світ", "My world");
    const enter = document.createElement("span");
    enter.className = "world-enter";
    enter.textContent = text("Зайти", "Visit");
    link.replaceChildren(photo, title, enter);
  }

  // Keep preload=none. A voice file is requested only after pressing Play.
  // The bars are a progress track. The playhead follows the audio clock.
  // Only numeric progress, scoped to the signed-in account for this tab.
  // Never store the recording or a chat partner's identifier.
  const progressKey = profile && "orysa:voice:v1:" + profile;
  let playing, denied = false;
  const noteState = new WeakMap();
  function readMarks() {
    try { return new Map(JSON.parse(sessionStorage.getItem(progressKey))); }
    catch { return new Map(); }
  }
  let marks = progressKey ? readMarks() : new Map();
  function remember(id, time, total) {
    if (!progressKey || !id || denied) return;
    const removed = marks.delete(id);
    if (time >= .5 && time < total - .5 && Number.isFinite(total)) {
      marks.set(id, [Math.round(time * 100) / 100, total]);
      if (marks.size > 24) marks.delete(marks.keys().next().value);
    } else if (!removed) return;
    try {
      if (marks.size) sessionStorage.setItem(progressKey, JSON.stringify([...marks]));
      else sessionStorage.removeItem(progressKey);
    } catch { /* Per-page controls still work with storage disabled. */ }
  }
  // Render a pair of paths rather than 48 layout boxes per message.
  function drawEnvelope(track, wave) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 192 32");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    const bars = document.createElementNS(svg.namespaceURI, "path");
    bars.setAttribute("d", Array.from(wave, (digit, i) => {
      const h = Math.max(.15, parseInt(digit, 16) * .92);
      return "M" + (2 + i * 4) + " " + (16 - h).toFixed(2) + "v" + (2 * h).toFixed(2);
    }).join(""));
    svg.append(bars, bars.cloneNode());
    track.classList.add("has-wave");
    track.prepend(svg);
  }

  // Only internal, measured quiet runs qualify. Leave a buffer on both
  // sides and never jump the media clock, even for incorrect metadata.
  function quietSpans(wave, total) {
    if (!(total > 0 && total <= 120)) return [];
    const spans = [];
    for (const gap of wave.matchAll(/0+/g)) {
      const stop = gap.index + gap[0].length;
      if (!gap.index || stop === wave.length) continue;
      const start = total * gap.index / wave.length + .25;
      const end = total * stop / wave.length - .25;
      if (end - start >= 1) spans.push([start, end]);
    }
    return spans;
  }
  function offerShortPauses(audio, host, wave, total) {
    let spans = quietSpans(wave, total);
    if (!spans.length) return;
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "note-focus";
    toggle.textContent = text("Паузи 2,5×", "Pauses 2.5×");
    toggle.setAttribute("aria-pressed", "false");
    toggle.title = text("Прискорити тихі фрагменти до 2,5×", "Speed quiet intervals up to 2.5×");
    host.append(toggle);
    let enabled = false, timer;
    function adjust() {
      clearTimeout(timer);
      if (toggle.parentElement !== host) return;
      let rate = audio.defaultPlaybackRate;
      if (enabled && !denied && host.isConnected && !document.hidden &&
          !audio.paused && !audio.ended && !audio.seeking && audio.readyState >= 3) {
        const now = audio.currentTime;
        const next = spans.find(([, end]) => end > now);
        if (next) {
          const [start, end] = next;
          if (now >= start) rate = 2.5;
          // timeupdate alone may arrive too late for the next syllable.
          const delay = ((now < start ? start : end) - now) * 1000 / rate;
          timer = setTimeout(adjust, Math.max(20, delay));
        }
      }
      if (audio.playbackRate !== rate) audio.playbackRate = rate;
      toggle.classList.toggle("compressing", rate === 2.5);
    }
    toggle.addEventListener("click", () => {
      if (denied) return;
      enabled = !enabled;
      toggle.setAttribute("aria-pressed", String(enabled));
      adjust();
    });
    audio.addEventListener("durationchange", () => {
      if (!Number.isFinite(audio.duration)) return;
      spans = quietSpans(wave, audio.duration);
      toggle.hidden = !spans.length;
      adjust();
    });
    for (const type of ["playing", "timeupdate", "pause", "ended", "seeking", "seeked", "waiting", "ratechange", "error", "voicevisibility"]) {
      audio.addEventListener(type, adjust);
    }
  }
  document.addEventListener("visibilitychange", () => playing?.dispatchEvent(new Event("voicevisibility")));
  function voiceNote(audio) {
    const host = audio.parentElement;
    const id = Number(audio.closest(".bubble-row")?.id.slice(4));
    let pending = 0, knownDuration = 0;
    function restore() {
      const mark = marks.get(id);
      const saved = Array.isArray(mark) && mark.every(Number.isFinite) && mark[0] > 0 && mark[0] < mark[1];
      pending = saved ? mark[0] : 0;
      knownDuration = saved ? mark[1] : Number(audio.dataset.seconds) || 0;
      sync();
    }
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
    const wave = audio.dataset.wave;
    if (/^[0-9a-f]{48}$/.test(wave)) drawEnvelope(track, wave);
    const timer = document.createElement("span");
    timer.className = "note-time";
    timer.setAttribute("aria-hidden", "true");
    slider.dir = timer.dir = "ltr";
    const duration = () => Number.isFinite(audio.duration) ? audio.duration : knownDuration;
    function clock(seconds) {
      return Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
    }
    function sync() {
      const total = duration(), elapsed = pending || (audio.ended ? 0 : audio.currentTime);
      const second = String(Math.floor(elapsed));
      if (host.dataset.elapsed !== second) host.dataset.elapsed = second;
      const fraction = total ? Math.min(1, elapsed / total) : 0;
      const pause = !audio.paused;
      play.classList.toggle("playing", pause);
      play.setAttribute("aria-label", pause ? text("Призупинити", "Pause") : elapsed ?
        text("Продовжити голосове", "Resume voice message") : text("Відтворити голосове", "Play voice message"));
      const label = total ? (elapsed ? clock(elapsed) + " / " : "") + clock(total) : "–:––";
      if (timer.textContent !== label) timer.textContent = label;
      host.classList.toggle("has-position", fraction > 0);
      play.disabled = denied;
      slider.disabled = denied || !total;
      slider.value = Math.round(fraction * 1000);
      slider.setAttribute("aria-valuetext", clock(elapsed) + " / " + clock(total));
      track.style.setProperty("--heard", fraction * 100 + "%");
    }
    function savePosition() {
      if (host.isConnected) remember(id, pending || (audio.ended ? 0 : audio.currentTime), duration());
    }
    audio.addEventListener("voicecue", ({detail: time}) => {
      if (denied || !host.isConnected || !Number.isFinite(time) || time < 0 || !(time < duration())) return;
      playing?.pause();
      if (!audio.paused) audio.pause();
      pending = audio.readyState ? 0 : time;
      if (audio.readyState) audio.currentTime = time;
      sync();
      savePosition();
      play.focus({preventScroll:true});
    });
    // A pre-play seek moves only the cursor. Request the file on Play.
    slider.addEventListener("input", () => {
      const time = duration() * slider.valueAsNumber / 1000;
      if (audio.readyState) audio.currentTime = time;
      else pending = time;
      sync();
    });
    slider.addEventListener("change", savePosition);
    audio.addEventListener("loadedmetadata", () => {
      if (pending && pending < duration()) audio.currentTime = pending;
      pending = 0;
    });
    for (const type of ["pause", "ended", "seeked"]) audio.addEventListener(type, savePosition);
    noteState.set(audio, {savePosition, restore});
    play.addEventListener("click", async () => {
      if (denied) return;
      if (!audio.paused) return audio.pause();
      if (playing && playing !== audio) playing.pause();
      playing = audio;
      try {
        if (audio.error) audio.load();
        await audio.play();
      } catch (error) {
        if (error.name === "AbortError") return;
        // Leave the browser's native recovery controls available.
        audio.pause();
        audio.playbackRate = audio.defaultPlaybackRate;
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
    restore();
    if (track.classList.contains("has-wave")) offerShortPauses(audio, host, wave, duration());
  }
  window.addEventListener("pagehide", () => {
    if (playing && !playing.paused) {
      playing.pause();
      noteState.get(playing)?.savePosition();
    }
  });
  window.addEventListener("pageshow", event => {
    if (!event.persisted || !progressKey || denied) return;
    marks = readMarks();
    // Restore cursors without causing any new network seeks.
    for (const audio of box.querySelectorAll(".note-media")) {
      if (!audio.readyState) noteState.get(audio)?.restore();
    }
  });
  box.addEventListener("messagechange", ({detail}) => {
    if (!detail?.deleted) return;
    if (playing && !playing.isConnected) { playing.pause(); playing = null; }
    remember(Number(detail.id), 0, 0);
  });
  box.addEventListener("chatdenied", () => {
    playing?.pause();
    for (const media of box.querySelectorAll(".note-media")) {
      remember(Number(media.closest(".bubble-row")?.id.slice(4)), 0, 0);
    }
    denied = true;
    for (const control of box.querySelectorAll(".voice-note :is(button,input)")) control.disabled = true;
  });
  document.querySelector(".voice-form input[type=file]")?.addEventListener("recordstart", () => playing?.pause());

  // Only bound the thumbnail ratio. The viewer always uses the original file.
  function fitPhoto(image) {
    if (!image.naturalWidth || !image.naturalHeight) return;
    const ratio = image.naturalWidth / image.naturalHeight;
    image.style.setProperty("--photo-ratio", Math.min(2.5,Math.max(9/16,ratio)));
  }
  box.addEventListener("load", event => {
    if (event.target.matches?.("img.chat-photo")) fitPhoto(event.target);
  },true);
  for (const image of box.querySelectorAll("img.chat-photo")) fitPhoto(image);

  function enhance(readThrough, ids) {
    const exact = new Set(ids);
    box.querySelectorAll(".world-invite:not(.ready)").forEach(roomCard);
    box.querySelectorAll("audio[controls]:not(.note-media,[data-music])").forEach(voiceNote);
    for (const row of box.querySelectorAll(".bubble-row.mine:not(.read)")) {
      const stamp = row.querySelector(".bubble-time");
      let check = stamp.querySelector(".receipt");
      const id = Number(row.id.slice(4));
      const read = stamp.textContent.includes("✓✓") || exact.has(id) || (readThrough && id <= readThrough);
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
    enhance(detail.read_through,detail.read_ids);
  });
})();

// Combine the existing missed-call filter with local search. No query in URLs.
(() => {
  const section = document.querySelector("main.calls-log .personal-history");
  const filters = section?.querySelector(".inbox-filters");
  const empty = filters?.nextElementSibling;
  if (!filters || empty?.getAttribute("role") !== "status") return;
  const uk = document.documentElement.lang === "uk";
  const viewer = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const buttons = Array.from(filters.querySelectorAll("button"));
  const original = empty.textContent;
  const normalize = text => text.normalize("NFKC").toLowerCase().trim();
  const entries = Array.from(section.querySelectorAll(".personal-call"), row => {
    const profile = row.querySelector('a[href^="/profile/"]');
    return {row, name:normalize((profile.querySelector(".call-person-name")?.textContent || profile.textContent)+" @"+profile.pathname.split("/").pop())};
  });
  const byContact = new Map();
  const stamp = new Intl.DateTimeFormat(document.documentElement.lang, {
    day:"numeric", month:"short", hour:"2-digit", minute:"2-digit"
  });
  for (const {row} of entries) {
    const path = row.querySelector('a[href^="/profile/"]').pathname;
    if (!byContact.has(path)) byContact.set(path, []);
    byContact.get(path).push(row);
  }
  const historySheet = document.createElement("dialog");
  historySheet.className = "contact-calls";
  section.append(historySheet);
  function details(row) {
    const {at, answered, ended} = row.dataset;
    const duration = Math.floor((Date.parse(ended) - Date.parse(answered)) / 1000);
    const date = Date.parse(at);
    let text = Number.isFinite(date) ? stamp.format(date) : "";
    if (Number.isFinite(duration) && duration >= 0) {
      const seconds = String(duration % 60).padStart(2,"0");
      text += " · " + Math.floor(duration / 60) + ":" + seconds;
    }
    return text;
  }
  function openContact(rows) {
    const first = rows[0];
    const profile = first.querySelector('a[href^="/profile/"]');
    const title = document.createElement("h2");
    title.textContent = profile.textContent;
    historySheet.setAttribute("aria-label", title.textContent);
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", uk ? "Закрити" : "Close");
    close.onclick = () => historySheet.close();
    title.append(close);
    const actions = document.createElement("div");
    actions.className = "call-again";
    for (const video of [false,true]) {
      const call = document.createElement("a");
      call.href = first.querySelector('a[href^="/calls/"]').pathname + (video ? "?mode=video" : "");
      call.textContent = video ? (uk ? "Відеодзвінок" : "Video call") : (uk ? "Передзвонити" : "Call back");
      actions.append(call);
    }
    const log = document.createElement("ol");
    for (const row of rows) {
      const event = document.createElement("li");
      event.classList.toggle("missed",row.classList.contains("call-missed"));
      event.textContent = row.querySelector(".muted").textContent;
      const date = document.createElement("time");
      date.dateTime = row.dataset.at;
      date.textContent = details(row);
      event.append(date);
      log.append(event);
    }
    historySheet.replaceChildren(title,actions,log);
    historySheet.showModal();
    historySheet.scrollTop = 0;
  }
  for (const rows of byContact.values()) for (const row of rows) {
    const summary = document.createElement("button");
    summary.type = "button";
    summary.className = "call-details";
    summary.setAttribute("aria-haspopup","dialog");
    summary.textContent = details(row) + "  ·  " + rows.length + " ›";
    summary.setAttribute("aria-label",(uk ? "Історія дзвінків" : "Call history") + " · " +
      row.querySelector('a[href^="/profile/"]').textContent + " · " + summary.textContent);
    summary.onclick = () => openContact(rows);
    const outcome = row.querySelector(".muted");
    outcome.after(summary);
    summary.prepend(outcome);
  }
  window.addEventListener("pagehide", () => historySheet.close());
  const search = document.createElement("input");
  search.type = "search";
  search.autocomplete = "off";
  search.className = "call-search";
  search.placeholder = uk ? "Ім’я або @нікнейм" : "Name or @username";
  search.setAttribute("aria-label", uk ? "Пошук серед останніх дзвінків" : "Search recent calls");
  filters.before(search);
  // One row per contact from the visible history. Never start media on open.
  const launch=document.createElement("button");
  launch.className="recent-launch";
  launch.type="button";
  launch.textContent="+";
  launch.setAttribute("aria-label",uk?"Новий виклик":"New call");
  launch.setAttribute("aria-haspopup","dialog");
  section.closest("main").querySelector("h1").append(launch);
  const sheet=document.createElement("dialog");
  sheet.className="recent-sheet";
  const heading=document.createElement("h2");
  heading.textContent=uk?"Новий виклик":"New call";
  sheet.setAttribute("aria-label",heading.textContent);
  const close=document.createElement("button");
  close.textContent="×";
  close.setAttribute("aria-label",uk?"Закрити":"Close");
  close.onclick=()=>sheet.close();
  heading.append(close);
  const find=search.cloneNode();
  find.className="recent-find";
  const list=document.createElement("div");
  const more=document.createElement("a");
  more.href="/messages";
  more.textContent=uk?"Усі чати →":"All chats →";
  sheet.append(heading,find,list,more);
  section.append(sheet);
  const people=new Map();
  for(const {row,name} of entries){
    const profile=row.querySelector('a[href^="/profile/"]');
    if(people.has(profile.pathname))continue;
    const item=document.createElement("div");
    item.className="recent-person";
    const title=document.createElement("strong");
    title.textContent=profile.textContent;
    const handle=document.createElement("small");
    handle.textContent="@"+profile.pathname.split("/").pop();
    title.append(handle);
    const face = profile.querySelector(".chat-face");
    if (face) item.append(face.cloneNode(true));
    item.append(title,...Array.from(row.querySelectorAll("a.chat-icon"),a=>a.cloneNode(true)));
    list.append(item);
    people.set(profile.pathname,{item,name});
  }
  const none=document.createElement("p");
  none.textContent=uk?"Серед недавніх немає збігів":"No recent contacts match";
  list.append(none);
  find.oninput=()=>{
    let any=false;
    for(const {item,name} of people.values()){
      item.hidden=!name.includes(normalize(find.value));
      if(!item.hidden)any=true;
    }
    none.hidden=any;
  };
  launch.onclick=()=>{find.value="";find.oninput();sheet.showModal();};
  sheet.onclose=()=>{find.value="";find.oninput();};
  window.addEventListener("pagehide",()=>sheet.close());
  filters.addEventListener("click",()=>{
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    entries.filter(e=>!e.row.hidden).slice(0,6).forEach(({row},i)=>{
      row.animate?.([{opacity:.55,transform:"translateY(5px)"},{opacity:1,transform:"none"}],
        {duration:180,delay:i*22,easing:"ease-out"});
    });
  });
  function apply() {
    const query = normalize(search.value);
    const missed = buttons[1]?.getAttribute("aria-pressed") === "true";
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
  // Match the inbox's keyboard interaction: moving focus is not a change of filter.
  filters.addEventListener("keydown", event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const index = buttons.indexOf(event.target);
    if (index < 0) return;
    const step = document.documentElement.dir === "rtl" ? -1 : 1;
    const target = {ArrowRight:index + step, ArrowLeft:index - step,
      Home:0, End:buttons.length - 1}[event.key];
    if (!Number.isInteger(target)) return;
    event.preventDefault();
    buttons[(target + buttons.length) % buttons.length].focus();
  });
  // Returning via browser history must preserve the selected call category.
  // Keep only the boolean category and scroll position on this history entry,
  // not the searched contact or any call details. Fresh visits remain unfiltered.
  section.addEventListener("click", event => {
    if (!viewer || event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (!event.target.closest(".personal-call a, .recent-sheet a, .contact-calls .call-again a")) return;
    try {
      const missed = buttons[1]?.getAttribute("aria-pressed") === "true";
      history.replaceState({...history.state, orysaCalls:{viewer,missed,y:search.value.trim() ? null : scrollY}}, "");
    } catch {}
  }, true);
  window.addEventListener("pageshow", event => {
    const last = history.state?.orysaCalls;
    if (!event.persisted && viewer && last?.viewer === viewer && typeof last.missed === "boolean") {
      buttons[last.missed ? 1 : 0]?.click();
      // The responsive dock can change the page's height on the first frame.
      // Restore after it lays out so a short viewport does not clamp the offset.
      if (Number.isFinite(last.y) && !location.hash) requestAnimationFrame(() =>
        requestAnimationFrame(() => window.scrollTo({top:last.y,behavior:"instant"})));
    }
    apply();
  });
  apply();
})();

// Enhance both initial and newly delivered voice notes without fetching audio.
(() => {
  const chat = document.querySelector("main .conversation");
  if (!chat) return;
  const uk = document.documentElement.lang === "uk";
  const selector = '.bubble audio[src^="/voice/"]:not([data-music])';
  const rates = [1,1.25,1.5,2];
  const owner = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const key = owner && "orysa:voice-rate:v1:" + owner;
  function readRate() {
    try {
      const speed = key && Number(sessionStorage.getItem(key));
      if (rates.includes(speed)) return speed;
    } catch {}
    return 1;
  }
  let preferred = readRate();
  const seen = new WeakSet();
  function setRate(audio) {
    audio.defaultPlaybackRate = audio.playbackRate = preferred;
  }
  function enhance(audio) {
    if (seen.has(audio)) return;
    seen.add(audio);
    const speed = document.createElement("button");
    speed.type = "button";
    speed.className = "voice-speed";
    function update() {
      speed.textContent = preferred+"×";
      speed.setAttribute("aria-label",(uk ? "Змінити швидкість, зараз " : "Change speed, currently ")+speed.textContent);
    }
    speed.addEventListener("click",() => {
      preferred = rates.find(value => value > preferred) || 1;
      if (key) try { sessionStorage.setItem(key, String(preferred)); } catch {}
      chat.querySelectorAll(selector).forEach(setRate);
      update();
    });
    audio.addEventListener("ratechange",update);
    audio.addEventListener("play",() => {
      if (audio.paused) return;
      for (const other of chat.querySelectorAll(selector)) if (other !== audio && !other.paused) other.pause();
    });
    audio.parentElement.classList.add("voice-note");
    audio.parentElement.append(speed);
    if (preferred !== 1) setRate(audio);
    update();
  }
  chat.querySelectorAll(selector).forEach(enhance);
  window.addEventListener("pageshow", event => {
    if (!event.persisted) return;
    preferred = readRate();
    chat.querySelectorAll(selector).forEach(setRate);
  });
  new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType !== 1) continue;
      if (node.matches(selector)) enhance(node);
      node.querySelectorAll(selector).forEach(enhance);
    }
  }).observe(chat,{subtree:true,childList:true});
})();

// The archive uses the currently authenticated page only.
(() => {
  const archive = document.querySelector(".saved-index");
  const filter = archive?.querySelector("input");
  if (filter) {
    const results = archive.querySelector(".saved-results");
    let pending, timer;
    filter.oninput = () => {
      clearTimeout(timer);
      pending?.abort();
      results.setAttribute("aria-busy", "true");
      const endpoint = new URL(location.pathname, location.origin);
      if (filter.value.trim()) endpoint.searchParams.set("q", filter.value.trim());
      timer = setTimeout(async () => {
        pending = new AbortController();
        const {signal} = pending;
        try {
          const response = await fetch(endpoint, {signal, cache:"no-store"});
          if (!response.ok || response.redirected) throw new Error();
          const doc = new DOMParser().parseFromString(await response.text(), "text/html");
          const found = doc.querySelector(".saved-results");
          const viewer = '.bottom-nav a[href^="/profile/"]';
          if (!found || doc.querySelector(viewer)?.pathname !== document.querySelector(viewer)?.pathname)
            throw new Error();
          if (signal.aborted) return;
          results.replaceChildren(...found.childNodes);
          history.replaceState(history.state, "", endpoint);
        } catch {
          if (!signal.aborted) results.textContent = document.documentElement.lang === "uk"
            ? "Пошук недоступний. Натисніть «Знайти», щоб повторити."
            : "Search unavailable. Submit to try again.";
        } finally {
          if (!signal.aborted) results.removeAttribute("aria-busy");
        }
      }, 280);
    };
  }
  const tabs = document.querySelector(".chat-inbox .inbox-filters");
  if (tabs) {
    const link = document.createElement("a");
    link.href = "/messages/saved/all";
    link.className = "saved-shortcut";
    link.textContent = document.documentElement.lang === "uk" ? "Збережені" : "Saved";
    const main = tabs.closest("main");
    function syncArchive() {
      if (main.querySelector(".chat-search").dataset.hasSaved === "1") tabs.after(link);
      else link.remove();
    }
    main.addEventListener("orysa:lists-updated", syncArchive);
    syncArchive();
  }
})();

// Recognize only standalone, unambiguous links. Never expand a short URL on
// Orysa's server or fetch third-party content while reading chat history.
function chatMusicLink(raw) {
  const text = raw.trim();
  if (text.length > 1600 || /[\s\\\x00-\x1f\x7f]/.test(text) ||
      !/^https:\/\/(music\.apple\.com|open\.spotify\.com|spotify\.link)\//i.test(text)) return;
  let url;
  try { url = new URL(text); } catch { return; }
  const spotify = url.hostname === "open.spotify.com";
  const short = url.hostname === "spotify.link";
  if (short || spotify) {
    if (short ? !/^\/[a-zA-Z0-9_-]{6,100}\/?$/.test(url.pathname) :
        !/^\/socialsession\/[a-zA-Z0-9_-]{8,100}\/?$/.test(url.pathname)) return;
    return {provider:"spotify",short,href:url.href};
  }
  const match = url.pathname.match(/^\/([a-z]{2})\/(album|song|playlist)\/(?:(?!%2f)([^/]{1,420})\/)?([0-9]{1,20}|pl\.[\w.-]{3,128})\/?$/i);
  if (!match || (match[2] === "playlist") !== match[4].startsWith("pl.")) return;
  const track = url.searchParams.get("i");
  if (track !== null && !/^\d{1,20}$/.test(track)) return;
  let title;
  try { title = decodeURIComponent(match[3] || "").replace(/-+/g," ").trim(); } catch { return; }
  if (/[\/\\\x00-\x1f]/.test(title)) return;
  url.search = "";
  url.hash = "";
  if (track && match[2] === "album") url.searchParams.set("i",track);
  const single = match[2] === "song" || url.searchParams.has("i");
  return {provider:"apple",href:url.href,embed:"https://embed.music.apple.com"+url.pathname+url.search,
    single,playlist:match[2] === "playlist",title:track ? "" : title};
}

function chatMusicExternal(link, label, cls) {
  const anchor = document.createElement("a");
  anchor.className = cls;
  anchor.href = link;
  anchor.rel = "noopener noreferrer";
  anchor.target = "_blank";
  anchor.textContent = label;
  return anchor;
}

// Apple controls both players. This coordinates a visual signal, never an
// indication of actual play/pause state or access to either user's account.
function setupAppleCue(box,t,path) {
  if (!box.matches("[data-poll-user]") || !document.querySelector(".attach-menu")) return;
  const params = new URLSearchParams(location.search);
  if (box.dataset.around || params.get("q") || params.get("before") || params.get("saved")==="1") return;
  let cue, current, start, expires, timer, request, switching = false, ignoreBefore = 0;
  const jump = document.createElement("button");
  jump.type = "button";
  jump.className = "apple-jump";
  jump.hidden = true;
  jump.textContent = t("♫ Запрошення Apple Music","♫ Apple Music invitation");
  document.querySelector(".conversation-head").append(jump);
  const reveal = card => card?.scrollIntoView({block:"center",behavior:"instant"});
  jump.onclick = () => reveal(current);
  const watch = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.target === current) {
      jump.hidden = entry.isIntersecting || !cue || cue.host || start !== null;
    }
  },{rootMargin:"-85px 0px -85px",threshold:.5});
  function paint(card, active) {
    const action = card.querySelector(".apple-duo");
    const status = card.querySelector(".apple-status");
    const frame = card.querySelector("iframe");
    let label = t("Слухати вдвох","Listen together"), detail = "", phase = "";
    if (active) {
      if (start === null) {
        phase = cue.host ? "waiting" : "invite";
        label = cue.host ? t("Очікуємо…","Waiting…") : t("Долучитися","Join in");
        detail = cue.host ? t("Щойно друг долучиться, почнеться відлік.","The countdown starts when your friend joins.") :
          t("Після відліку кожен натискає ▶︎.","Press ▶ in the player after the countdown.");
      } else {
        const seconds = Math.ceil((start-performance.now())/1000);
        if (seconds > 0) {
          phase = "count";
          label = t("Старт через ","Start in ")+seconds;
          detail = t("На «Старт» натисни ▶︎ у плеєрі.","On Go, press ▶ in the player.");
        } else if (seconds > -4) {
          phase = "now";
          label = t("Старт!","Go!");
          detail = t("Натисни ▶︎ у плеєрі Apple.","Press ▶ in the Apple player.");
        } else {
          phase = "again";
          label = t("Ще один відлік","Count again");
        }
      }
    }
    if (!frame && ["waiting","count","now"].includes(phase)) label = t("Відкрити плеєр","Open player");
    if (label !== action.textContent) action.textContent = label;
    action.disabled = active && (!!request || (!!frame && ["count","now","waiting"].includes(phase)));
    if (detail !== status.textContent) status.textContent = detail;
    status.hidden = !detail;
    card.dataset.phase = phase;
  }
  function refresh() {
    clearTimeout(timer);
    const now = performance.now();
    if (now >= expires) cue = null;
    const target = cue && box.querySelector("#msg-"+cue.id+" .music-apple");
    if (target !== current) {
      watch?.disconnect();
      if (current?.isConnected) paint(current,false);
      current = target;
      if (current) watch?.observe(current);
      jump.hidden = true;
    }
    if (!cue) return;
    if (cue.host || start !== null) jump.hidden = true;
    if (current) paint(current,true);
    const next = start === null || now >= start+4000 ? expires-now :
      (start-now+10000)%1000+12;
    timer = setTimeout(refresh,Math.max(10,Math.min(next,expires-now)));
  }
  function sync(state,since) {
    const now = performance.now();
    if (state) {
      // Use the monotonic clock and compensate for half the round-trip time.
      const sample = now - Math.min(500,(now-since)/2);
      if (cue?.session !== state.session || start === null) {
        start = state.until === null ? null : sample+state.until;
      }
      expires = sample+state.remaining;
    }
    cue = state;
    refresh();
  }
  box.addEventListener("chatupdate",({detail}) => {
    if (!request && detail.pollStart >= ignoreBefore && "apple_cue" in detail) {
      sync(detail.apple_cue,detail.pollStart);
    }
  });
  async function change(card, cancel) {
    if (request || !navigator.onLine) return;
    const id = Number(card.closest(".bubble-row").id.slice(4));
    const same = id === cue?.id;
    if (cancel && !same) return;
    const button = card.querySelector(".apple-duo");
    const since = performance.now();
    const task = request = new AbortController();
    const deadline = setTimeout(() => task.abort(),8000);
    button.disabled = true;
    try {
      const data = await postJson(path+"/listen",{
        action:cancel ? "apple-cancel" : "apple-ready", id,
        session:same ? cue.session : undefined,
        url:card.parentElement.dataset.rawBody.trim()
      },task.signal);
      if (!data.ok) throw new Error();
      sync(data.apple_cue,since);
    } catch (err) {
      if (!cancel) showToast(err.rejected ? err.message : T.requestError,"error");
    } finally {
      clearTimeout(deadline);
      request = null;
      ignoreBefore = performance.now();
      if (card.isConnected) paint(card,card===current);
      if (!cancel && card === current && !card.querySelector("iframe") && (cue.host || start !== null)) {
        change(card,true);
      }
      box.dispatchEvent(new Event("chatrefresh"));
    }
  }
  box.addEventListener("click",e => {
    const button = e.target.closest(".apple-duo");
    if (!button || request) return;
    const card = button.closest(".music-apple");
    if (!card.querySelector("iframe")) {
      // A new invitation replaces the previous one in the same transaction.
      switching = true;
      try { card.querySelector(".music-open").click(); }
      finally { switching = false; }
    }
    reveal(card);
    if (card === current && ["waiting","count","now"].includes(card.dataset.phase)) paint(card,true);
    else change(card,false);
  });
  box.addEventListener("appleclosed",e => {
    if (!switching && e.target === current && (start !== null || cue.host)) change(current,true);
  });
  window.addEventListener("offline",() => sync(null,0));
  window.addEventListener("pagehide",() => {
    if (cue && current?.querySelector("iframe") && (cue.host || start !== null)) {
      fetch(path+"/listen",{method:"POST",keepalive:true,
        headers:{"Content-Type":"application/json","Accept":"application/json","X-CSRF-Token":csrfToken()},
        body:JSON.stringify({action:"apple-cancel",id:cue.id,session:cue.session})}).catch(()=>{});
    }
    sync(null,0);
  });
  box.dataset.appleCues = "1";
}

function appleShareGuide(link,t) {
  const dialog = document.createElement("dialog");
  dialog.className = "music-share apple-guide";
  dialog.setAttribute("aria-label","SharePlay");
  const head = document.createElement("div");
  head.className = "music-share-head";
  const title = document.createElement("strong");
  title.textContent = t("SharePlay на iPhone","SharePlay on iPhone");
  const close = document.createElement("button");
  close.className = "music-cancel";
    // Retain the initial hit target while WebKit dismisses the keyboard.
    close.addEventListener("pointerdown",event=>{
      if(!event.isPrimary||event.button!==0)return;
      event.preventDefault();
      try{close.setPointerCapture(event.pointerId);}catch{}
    });

  close.setAttribute("aria-label",T.close);
  close.textContent = "×";
  close.onclick = () => dialog.close();
  head.append(title,close);
  const list = document.createElement("ol");
  for (const step of [
    t("Відкрий трек в Apple Music.","Open this music in the Apple Music app on iPhone."),
    t("У меню «…» вибери «Поділитися» → SharePlay.","Tap … → Share → SharePlay."),
    t("Вибери контакт і «Повідомлення», тоді натисни ▶.","Pick a contact and Messages, then tap Play."),
    t("Друг натискає назву вгорі чату iMessage й вибирає «Відкрити».","Your friend taps the title at the top of iMessage and chooses Open.")
  ]) {
    const item = document.createElement("li");
    item.textContent = step;
    list.append(item);
  }
  const hint = document.createElement("p");
  hint.className = "music-help";
  hint.textContent = t("Повернись до Orysa. Пауза й перемотування спільні. Обом потрібен доступ до музики та iMessage.",
    "Return to Orysa while listening. Pause and seek together. Both need access to the music and iMessage.");
  dialog.append(head,list,hint,chatMusicExternal(link.href,t("В Apple Music ↗","Open Apple Music ↗"),"btn music-send"));
  document.body.append(dialog);
  dialog.onclose = () => dialog.remove();
  dialog.showModal();
}

function chatMusicCard(content, link, t) {
  const apple = link.provider === "apple";
  const name = apple ? "Apple Music" : link.short ? "Spotify" : "Spotify Jam";
  const card = document.createElement("span");
  card.className = "music-card music-"+link.provider;
  const badge = document.createElement("span");
  badge.className = "music-mark";
  badge.setAttribute("aria-hidden","true");
  badge.textContent = apple ? "♫" : "♬";
  const info = document.createElement("span");
  const title = document.createElement("strong");
  title.textContent = name;
  const hint = document.createElement("small");
  hint.textContent = apple ? (link.title || (link.single ? t("Пісня","Song") :
    link.playlist ? t("Плейлист","Playlist") : t("Альбом","Album"))) :
    (link.short ? "spotify.link" : t("Для двох · Premium","Remote · Premium"));
  info.append(title,hint);
  card.append(badge,info);
  if (!apple) {
    card.append(chatMusicExternal(link.href,link.short ? t("Відкрити Spotify ↗","Open Spotify ↗") :
      t("Долучитися до Jam ↗","Join Jam ↗"),"music-open"));
  } else {
    const open = document.createElement("button");
    open.type = "button";
    open.className = "music-open";
    const duo = content.closest('[data-apple-cues="1"]');
    function setOpen(active) {
      const text = active ? t("Закрити плеєр","Close player") : t("Слухати в чаті","Play in chat");
      open.textContent = duo ? (active ? "×" : "▶") : text;
      open.title = text;
      open.setAttribute("aria-label",text);
      open.setAttribute("aria-expanded",String(active));
    }
    setOpen(false);
    const external = chatMusicExternal(link.href,"↗","music-out");
    external.setAttribute("aria-label",t("Відкрити в Apple Music","Open in Apple Music"));
    if (duo) {
      card.classList.add("apple-pair");
      const action = document.createElement("button");
      action.type = "button";
      action.className = "apple-duo";
      action.textContent = t("Слухати вдвох","Listen together");
      const status = document.createElement("small");
      status.className = "apple-status";
      status.setAttribute("role","status");
      status.hidden = true;
      const guide = document.createElement("button");
      guide.type = "button";
      guide.className = "apple-guide-open";
      guide.textContent = t("Синхронно з SharePlay ›","Sync with SharePlay ›");
      guide.onclick = () => appleShareGuide(link,t);
      card.append(external,action,open,status,guide);
    } else card.append(open,external);
    open.onclick = () => {
      const existing = card.querySelector("iframe");
      if (existing) {
        existing.remove();
        setOpen(false);
        card.dispatchEvent(new Event("appleclosed",{bubbles:true}));
        return;
      }
      document.querySelector('.music-apple .music-open[aria-expanded="true"]')?.click();
      document.dispatchEvent(new Event("orysa:apple-player"));
      const frame = document.createElement("iframe");
      frame.title = name;
      frame.referrerPolicy = "no-referrer";
      frame.allow = "encrypted-media; autoplay";
      frame.sandbox = "allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation";
      frame.height = link.single ? "175" : "350";
      frame.src = link.embed;
      card.append(frame);
      setOpen(true);
      requestAnimationFrame(() => card.scrollIntoView({block:"nearest",behavior:"instant"}));
    };
  }
  content.replaceChildren(card);
}

// Message commands for both the first server page and new arrivals.
(() => {
  const box = document.querySelector(".direct-chat .conversation[data-poll-user], .group-chat .conversation[data-group]");
  if (!box || !window.HTMLDialogElement) return;
  const group = box.dataset.group;
  const editor = document.querySelector(".message-form textarea[name=body]");
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const path = document.querySelector(".message-form").getAttribute("action");
  if (!group) setupAppleCue(box,t,path);
  const element = (tag, cls, label) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (label) node.textContent = label;
    return node;
  };
  const icons = {
    lock:"M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
    hide:"M3 3l18 18M8 5.4a10.6 10.6 0 0 1 4-.8C18.2 4.6 22 12 22 12a20 20 0 0 1-3.1 4.1M15.9 18.6a10.4 10.4 0 0 1-3.9.8C5.8 19.4 2 12 2 12a20 20 0 0 1 3.1-4.1M10 10a3 3 0 0 0 4 4",
    show:"M2 12S5.6 4.8 12 4.8 22 12 22 12s-3.6 7.2-10 7.2S2 12 2 12Zm13.2 0a3.2 3.2 0 1 1-6.4 0 3.2 3.2 0 1 1 6.4 0Z",
    quote:"M4 5h6v7H6c0 4 1 5 3 6M14 5h6v7h-4c0 4 1 5 3 6",
    reply:"M10 5 3 11l7 6v-4c6 0 9 1 11 6 0-8-4-10-11-10Z",
    copy:"M9 8h10a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2ZM16 5V3H3v13h1",
    save:"M6 3h12v18l-6-4-6 4Z",
    profile:"M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21a8 7 0 0 1 16 0",
    phone:"M7 3H4Q2 3 3 7a19 19 0 0 0 14 14q4 1 4-1v-4l-5-2-2 2a16 16 0 0 1-6-6l2-2Z",
    video:"M3 6h12v12H3zM15 10l6-4v12l-6-4",
    mute:"M4 9v6h4l5 4V5L8 9ZM17 10l5 5m0-5-5 5",
    sound:"M4 9v6h4l5 4V5L8 9ZM17 8q4 4 0 8M20 5q6 7 0 14",
    pin:"M8 3h8l-1 7 4 4v1H5v-1l4-4Zm4 12v6",
    edit:"m4 16 12-12a2.8 2.8 0 0 1 4 4L8 20l-5 1ZM14 6l4 4",
    forward:"m14 5 7 6-7 6v-4c-6 0-9 1-11 6 0-8 4-10 11-10Z",
    select:"M4 4h16v16H4zM8.5 12.5l2.5 2.5 5-6",
    delete:"M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
    report:"M5 21V4c5-4 9 4 15 0v10c-6 4-10-4-15 0",
    clock:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",
    search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
    more:"M5 12h.2m6.7 0h.2m6.7 0h.2",
    back:"M14.5 5 7.5 12l7 7",
    block:"M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M6 6l12 12",
    smile:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M9 10v.6m6-.6v.6M8.5 14a4.2 4.2 0 0 0 7 0",
    close:"m6 6 12 12M6 18 18 6"
  };
  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    const line = document.createElementNS(ns, "path");
    line.setAttribute("d", icons[name]);
    svg.append(line);
    return svg;
  }
  function makeButton(label, name) {
    const button = element("button", "dm-item", label);
    button.type = "button";
    if (name) button.prepend(icon(name));
    return button;
  }
  const tools = document.querySelector(group ? ".group-options" : ".chat-tools");
  const saved = element("a", "dm-item", t("Збережені в цьому чаті", "Saved in this chat"));
  const thread = group ? "/chats/" + group : path;
  const topic = Number(box.dataset.topic) || 0;
  const readOnly = box.dataset.reader === "1";
  saved.href = thread + "?saved=1" + (topic ? "&topic=" + topic : "");
  const menu = document.querySelector(".topic-picker");
  if (menu) {
    document.querySelector(".topic-toggle").onclick = () => {
      const viewer = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
      for (const link of menu.querySelectorAll(".topic-links a")) {
        link.querySelector(".topic-draft")?.remove();
        try {
          if (viewer && sessionStorage.getItem("orysa-draft:" + viewer + ":" + path + link.search + ":")?.trim()) {
            link.append(element("small","topic-draft",t("Чернетка","Draft")));
          }
        } catch {}
      }
      menu.showModal();
    };
    menu.addEventListener("close", () => {
      menu.querySelector(".bot-token")?.remove();
    });
    menu.onclick = async event => {
      const api = event.target.closest(".bot-api");
      if (api) {
        const enable = api.dataset.mode === "connect";
        const explain = enable
          ? t("Зовнішній бот замінить автоматичну відповідь. Він отримає назву команди й одноразовий запит без учасників і тексту чату. Під’єднати?", "Replace the automatic reply with a bot receiving only the command and a one-use ticket?")
          : t("Відкликати ключ, очистити чергу й повернути автоматичні відповіді?", "Revoke the key, clear pending requests and restore automatic replies?");
        if (!confirm(explain)) return;
        api.disabled = true;
        try {
          const result = await postJson(thread + "/" + api.dataset.mode, {command:api.dataset.command});
          if (!result.ok) throw new Error();
          if (!enable) return location.reload();
          menu.querySelector(".bot-token")?.remove();
          const note = element("div","bot-token");
          const output = element("input","");
          output.readOnly = true;
          output.value = result.token;
          output.setAttribute("aria-label",t("Ключ бота","Bot key"));
          output.onclick = () => output.select();
          note.append(element("small","",t("Ключ видно один раз. Передайте його лише своєму сервісу.","Shown once. Give this key only to your service.")),
            output,element("code","","GET /api/v1/bot/updates"),element("code","","POST /api/v1/bot/reply"));
          api.after(note);
          api.dataset.mode = "disconnect";
          api.textContent = t("Від’єднати API","Disconnect API");
          output.focus();
          output.select();
        } catch { showToast(T.requestError); }
        finally { api.disabled = false; }
        return;
      }
      if (event.target === menu || event.target.closest(".topic-picker > div:first-child > button")) menu.close();
      const command = event.target.closest("[data-command-text]");
      if (!command || readOnly) return;
      menu.close();
      editor.setRangeText(command.dataset.commandText,editor.selectionStart,editor.selectionEnd,"end");
      editor.dispatchEvent(new Event("input",{bubbles:true}));
      editor.focus();
    };
  }
  saved.prepend(icon("save"));
  if (tools) {
    tools.querySelector(".sheet-head")?.after(saved);
    if (group) {
      const find = element("form", "chat-search");
      find.action = thread;
      if (topic) {
        const current = element("input","");
        current.type = "hidden";
        current.name = "topic";
        current.value = topic;
        find.append(current);
      }
      const field = element("input","");
      field.name = "q";
      field.type = "search";
      field.placeholder = t("Пошук у групі","Search group");
      field.setAttribute("aria-label",field.placeholder);
      field.maxLength = 100;
      find.append(field, element("button","btn btn-secondary", t("Знайти","Search")));
      saved.before(find);
    } else if (!document.querySelector(".assistant-chips")) {
      setupDelivery();
      if (box.dataset.secret === "1") {
        const secret = element("a","dm-item secret-launch",t("Секретний чат","Secret chat"));
        secret.href = path + "/secret";
        secret.prepend(icon("lock"));
        saved.after(secret);
      }
    }
  }

  if (!group && tools) {
    const search = tools.querySelector(".chat-search");
    const submit = search.querySelector("button");
    submit.setAttribute("aria-label",submit.textContent);
    submit.replaceChildren(icon("search"));
    const shortcuts = element("div","dm-shortcuts");
    saved.setAttribute("aria-label", saved.textContent);
    saved.replaceChildren(icon("save"), t("Збережені","Saved"));
    shortcuts.append(...tools.querySelectorAll(":scope > .dm-item"));
    const block = tools.querySelector('a[href$="#block"]');
    if (block) block.prepend(icon("block"));
    const contact = element("div","dm-contact-actions");
    const header = document.querySelector(".conversation-head");
    for (const [selector, glyph, label] of [
      [".author-name","profile",t("Профіль","Profile")],
      [".chat-call","phone",t("Дзвінок","Voice")],
      [".chat-video","video",t("Відео","Video")]
    ]) {
      const target = header?.querySelector(selector);
      if (!target) continue;
      const option = makeButton(label,glyph);
      // Follow the same live availability and access checks as the header.
      const sync = () => { option.disabled = !target.hasAttribute("href") || target.getAttribute("aria-disabled") === "true"; };
      sync();
      new MutationObserver(sync).observe(target,{attributes:true,attributeFilter:["href","aria-disabled"]});
      option.onclick = () => {
        if (!target.isConnected || !target.hasAttribute("href")) return;
        tools.close();
        target.click();
      };
      contact.append(option);
    }
    search.before(contact, shortcuts);
    const params = new URLSearchParams(location.search);
    if (box.dataset.inboxId && window.orysaChatActions && !box.dataset.around &&
        !params.get("before") && !params.get("q") && params.get("saved") !== "1" &&
        !document.querySelector(".assistant-chips")) {
      const row = element("div","chat-manage-row");
      const move = makeButton("");
      const remove = makeButton(t("Видалити для себе","Delete for me"),"delete");
      const hint = element("small","chat-manage-hint",
        t("Вхід за паролем Orysa або ключем доступу.","Unlock with your Orysa password or a passkey."));
      const pin = makeButton("");
      const mute = makeButton("");
      row.append(pin,mute,move,remove,hint);
      for (const [control, key] of [[pin,"pinned"],[mute,"muted"]]) {
        control.onclick = async () => {
          if (control.disabled) return;
          control.disabled = true;
          const enabled = box.dataset[key] !== "1";
          try {
            const ok = await window.orysaChatActions({kind:"direct", target:Number(box.dataset.inboxId),
              action:control.dataset.action, fromThread:true});
            if (ok && box.isConnected) {
              box.dataset[key] = enabled ? "1" : "0";
              sync();
            }
          } finally { control.disabled = false; }
        };
      }
      tools.insertBefore(row,block);
      const back = document.querySelector(".conversation-head .chat-back");
      function sync() {
        const hidden = box.dataset.hidden === "1";
        row.hidden = Number(box.dataset.lastId) <= 0;
        const pinned = box.dataset.pinned === "1", muted = box.dataset.muted === "1";
        pin.dataset.action = pinned ? "unpin" : "pin";
        mute.dataset.action = muted ? "unmute" : "mute";
        pin.replaceChildren(icon("pin"), pinned ? t("Відкріпити","Unpin") : t("Закріпити","Pin to top"));
        mute.replaceChildren(icon(muted ? "sound" : "mute"),
          muted ? t("Увімкнути сповіщення","Unmute messages") : t("Без сповіщень","Mute messages"));
        move.dataset.action = hidden ? "show" : "hide";
        move.replaceChildren(icon(move.dataset.action), hidden ? t("Повернути","Restore") : t("Приховати","Hide chat"));
        hint.hidden = hidden;
        if (back) back.href = hidden ? "/messages?hidden=1" : "/messages";
      }
      sync();
      new MutationObserver(sync).observe(box,{attributes:true,attributeFilter:["data-hidden","data-last-id"]});
      remove.dataset.action = "delete";
      for (const control of [move,remove]) control.onclick = () => {
        tools.close();
        window.orysaChatActions({kind:"direct",target:Number(box.dataset.inboxId),href:thread,
          name:document.querySelector(".conversation-head .author-name")?.textContent || box.dataset.pollUser,
          through:Number(box.dataset.lastId),hidden:box.dataset.hidden === "1",
          action:control.dataset.action,fromThread:true});
      };
    }
    tools.addEventListener("click", e => {
      if (e.target === tools && outsidePanel(tools,e)) tools.close();
    });
  }

  function outsidePanel(panel, event) {
    const r = panel.getBoundingClientRect();
    return event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom;
  }

  function setupDelivery() {
    const composer = document.querySelector(".message-form");
    const input = composer.querySelector("#reply-box");
    const trigger = makeButton(t("Тихо або за розкладом", "Silent or scheduled send"),"clock");
    trigger.setAttribute("aria-label",trigger.textContent);
    trigger.replaceChildren(icon("clock"),t("За розкладом","Schedule"));
    saved.after(trigger);
    const panel = element("dialog","dm-delivery chat-sheet broadcast-sheet");
    const title = t("Параметри надсилання", "Send options");
    panel.setAttribute("aria-label",title);
    const head = element("div","sheet-head");
    const close = makeButton("","close");
    close.setAttribute("aria-label",T.cancel);
    close.onclick = () => panel.close();
    head.append(element("h2","",title),close);
    const draft = element("div","dm-draft");
    const form = element("form","dm-schedule");
    const when = element("input","");
    when.type = "datetime-local";
    when.required = true;
    when.setAttribute("aria-label", t("Місцевий час","Local time"));
    const online = makeButton(t("Коли співрозмовник відкриє чат","When they open this chat"));
    online.hidden = box.dataset.wait !== "1";
    online.onclick = () => submit({send_at:"online"});
    const scheduled = makeButton(t("Запланувати","Schedule"),"clock");
    scheduled.type = "submit";
    const quiet = makeButton(t("Надіслати без сповіщення","Send without notification"));
    quiet.dataset.command = "silent";
    const queue = element("div","dm-queue");
    const label = element("h3","",t("Заплановані","Scheduled"));
    const status = element("div","muted");
    status.setAttribute("role","status");
    form.append(quiet,online,element("label","",t("Місцевий час","Local time")),when,scheduled);
    panel.append(head,draft,form,label,queue,status);
    document.body.append(panel);
    function render(items) {
      queue.replaceChildren();
      status.textContent = items.length ? "" : t("Немає запланованих повідомлень","No scheduled messages");
      for (const item of items) {
        const row = element("div","dm-queue-row");
        const local = item.send_at === "online" ? t("Коли відкриє чат","When they open the chat") :
          new Date(item.send_at).toLocaleString(uk ? "uk-UA" : "en",
          {dateStyle:"medium",timeStyle:"short"});
        const remove = makeButton(t("Скасувати","Cancel"));
        row.append(element("strong","",item.failed ? t("Не надіслано","Not sent") : local),
          element("span","",item.body),remove);
        remove.onclick = async () => {
          if (!await confirmSheet(t("Скасувати заплановане повідомлення?","Cancel scheduled message?"))) return;
          try {
            const result = await postJson(path + "/scheduled/" + item.id + "/cancel", {});
            render(result.scheduled);
          } catch (err) {status.textContent = err.message;}
        };
        queue.append(row);
      }
    }
    async function open() {
      if (tools.open) tools.close();
      if (panel.open) return;
      const next = new Date(Date.now() + 3600000);
      when.value = new Date(next - next.getTimezoneOffset() * 60000).toISOString().slice(0,16);
      when.setCustomValidity("");
      form.hidden = !input.value.trim();
      draft.textContent = input.value.trim() || t("Спершу введіть текст у чаті.","Enter a message in the chat first.");
      status.textContent = "";
      queue.replaceChildren();
      panel.showModal();
      try {
        const result = await fetch(path + "/scheduled", {cache:"no-store"});
        if (!result.ok) throw new Error();
        render((await result.json()).scheduled);
      } catch {status.textContent = T.requestError;}
    }
    function submit(detail) {
      panel.close();
      composer.dispatchEvent(new CustomEvent("sendoptions",{detail}));
    }
    quiet.onclick = () => submit({silent:true});
    when.oninput = () => when.setCustomValidity("");
    form.onsubmit = e => {
      e.preventDefault();
      const due = new Date(when.value);
      if (!(due > new Date())) {
        when.setCustomValidity(t("Оберіть майбутній час","Choose a future time"));
        return when.reportValidity();
      }
      submit({send_at:due.toISOString()});
    };
    trigger.onclick = open;
    const send = composer.querySelector("button[type=submit]");
    send.addEventListener("contextmenu", e => { e.preventDefault(); open(); });
  }
  let loading;
  function inbox() {
    if (!loading) loading = (async () => {
      const response = await fetch("/messages", {cache: "no-store", credentials:"same-origin"});
      if (!response.ok || response.redirected) throw new Error(T.requestError);
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      if (page.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname !==
          document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname) throw new Error(T.requestError);
      return [...page.querySelectorAll('a.dialog[href^="/messages/"], a.dialog[href^="/chats/"]')]
        .filter(a => (a.querySelector(".avatar-mini") || a.pathname.startsWith("/chats/")) && !a.querySelector(".badge-ai"));
    })().catch(e => { loading = null; throw e; });
    return loading;
  }
  function filterPeople(container) {
    const field = element("input", "dm-filter");
    field.type = "search";
    field.placeholder = t("Пошук чатів", "Search chats");
    field.setAttribute("aria-label", field.placeholder);
    const empty = element("span", "muted", t("Збігів немає", "No matches"));
    empty.hidden = true;
    field.oninput = () => {
      const query = field.value.trim().toLowerCase().replace(/^@/, "");
      let matches = 0;
      for (const entry of container.querySelectorAll(".dm-contact")) {
        entry.hidden = !entry.dataset.match.includes(query);
        if (!entry.hidden) matches++;
      }
      empty.hidden = matches > 0;
    };
    container.prepend(field, empty);
    return field;
  }
  function contact(source) {
    const entry = element("button", "dm-contact");
    entry.type = "button";
    const name = source.querySelector(".author-name").textContent.trim();
    const handle = source.pathname.split("/").pop();
    entry.dataset.match = (name + " " + handle).toLowerCase();
    const meta = element("span", "dm-contact-meta");
    meta.append(element("strong", "", name), element("span","muted", "@" + handle));
    const sourceAvatar = source.querySelector(".avatar-mini");
    const avatar = sourceAvatar ? document.importNode(sourceAvatar,true) :
      element("span","avatar-mini group-symbol", name[0]);
    if (avatar.matches("canvas")) paintIdentity(avatar);
    entry.append(avatar, meta);
    if (source.pathname === thread) entry.setAttribute("aria-current","page");
    return entry;
  }
  // Inline markup is stored as text. No user text is interpreted as HTML.
  const formats = [
    ["**","strong","B",t("Жирний","Bold"),"b"],
    ["__","em","I",t("Курсив","Italic"),"i"],
    ["++","u","U",t("Підкреслений","Underline"),"u"],
    ["~~","s","S",t("Закреслений","Strikethrough")],
    ["`","code","<>",t("Моноширинний","Monospace")],
    [">>","q","❞",t("Цитата","Quote")],
    ["||","button","◉",t("Спойлер","Spoiler")]
  ];
  function formatBody(content) {
    const body = content.textContent;
    content.dataset.rawBody = body;
    const music = !group && chatMusicLink(body);
    if (music) return chatMusicCard(content,music,t);
    const nodes = document.createDocumentFragment();
    function inline(text) {
      const pattern = /(\*\*|__|\+\+|~~|\x60|>>)([\s\S]+?)\1/g;
      let start = 0;
      for (const match of text.matchAll(pattern)) {
        nodes.append(text.slice(start,match.index));
        const fmt = formats.find(f => f[0] === match[1]);
        nodes.append(element(fmt[1],"msg-inline",match[2]));
        start = match.index + match[0].length;
      }
      nodes.append(text.slice(start));
    }
    let start = 0;
    for (const match of body.matchAll(/\|\|([\s\S]+?)\|\|/g)) {
      inline(body.slice(start,match.index));
      const spoiler = element("button","msg-spoiler","•••");
      spoiler.type = "button";
      function reveal(open) {
        spoiler.setAttribute("aria-expanded",String(open));
        spoiler.textContent = open ? match[1] : "•••";
        spoiler.setAttribute("aria-label", open ? match[1] + " · " + t("Сховати","Hide") :
          t("Відкрити спойлер","Reveal spoiler"));
      }
      reveal(false);
      spoiler.onclick = () => reveal(spoiler.getAttribute("aria-expanded") !== "true");
      nodes.append(spoiler);
      start = match.index + match[0].length;
    }
    inline(body.slice(start));
    content.replaceChildren(nodes);
  }

  function setupFormat(input) {
    const bar = element("div","format-bar");
    bar.setAttribute("role","group");
    bar.setAttribute("aria-label", t("Форматування","Formatting"));
    bar.hidden = true;
    if (input === editor) input.form.prepend(bar);
    else input.before(bar);
    function wrap(marker) {
      const {selectionStart:a,selectionEnd:b,value} = input;
      if (b <= a) return;
      const remove = value.slice(a - marker.length,a) === marker && value.slice(b,b+marker.length) === marker;
      if (!remove && value.length + 2*marker.length > input.maxLength) {
        showToast(t("Завеликий текст","Message too long"),"error");
        return;
      }
      const part = value.slice(a,b);
      input.focus({preventScroll:true});
      if (remove) input.setRangeText(part,a-marker.length,b+marker.length,"end");
      else input.setRangeText(marker+part+marker,a,b,"end");
      input.dispatchEvent(new Event("input",{bubbles:true}));
      bar.hidden = true;
    }
    for (const [marker,tag,label,title,key] of formats) {
      const action = element("button","format-"+tag,label);
      action.type = "button";
      action.title = title;
      action.setAttribute("aria-label",title);
      action.onmousedown = e => e.preventDefault();
      action.onclick = () => wrap(marker);
      bar.append(action);
      if (key) input.addEventListener("keydown", e => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === key && input.selectionEnd > input.selectionStart) {
          e.preventDefault();
          wrap(marker);
        }
      });
    }
    function sync() { bar.hidden = input.selectionStart === input.selectionEnd; }
    for (const name of ["select","input","keyup","click","selectionchange"]) input.addEventListener(name,sync);
    input.addEventListener("blur", e => {
      if (!bar.contains(e.relatedTarget)) bar.hidden = true;
    });
  }
  setupFormat(editor);


  function textNode(row) {
    return row.querySelector(".bubble > p:not(:has(a.world-invite,a.chat-file,audio,video,img,.note-play))");
  }
  function syncPin(changes = []) {
    const pinned = box.querySelector('.bubble-row[data-pinned="1"]');
    let banner = document.querySelector(".pinned-banner");
    const external = Number(banner?.dataset.externalPin);
    const previous = external && banner.querySelector("a")?.textContent;
    const changed = [...changes].reverse().find(item => item.pinned && !item.deleted);
    const lost = changes.some(item => item.id === external && (item.deleted || !item.pinned));
    const other = !group && !box.dataset.around && !pinned &&
      (external || !location.search) && (changed?.id || (!lost && external));
    if (!pinned && !other) return banner?.remove();
    if (!banner) {
      banner = element("p", "pinned-banner");
      banner.setAttribute("role","status");
      box.before(banner);
    }
    const preview = pinned ? chatExcerpt(textNode(pinned)) : changed?.body || (other === external && previous);
    const link = element("a","",(preview || t("Вкладення", "Attachment")).slice(0,120));
    if (other) banner.dataset.externalPin = other;
    else delete banner.dataset.externalPin;
    link.href = other ? thread + "?around=" + other + "#msg-" + other : "#" + pinned.id;
    banner.replaceChildren(icon("pin"),link);
  }
  const emojis = ["❤️","🔥","😂","😮","😢","👏",
    "😍", "🥰", "😘", "🥹", "🤣", "😊", "😎", "🤔", "😱", "😡", "🤯", "🤗", "😴", "🙈", "👍", "👎", "🫶", "🙏", "💯", "🎉", "✨", "💜", "💔", "😻"];
  const meanings = uk ? ["Люблю","Вогонь","Смішно","Вау","Сумно","Браво",
    "Закоханість", "Ніжність", "Поцілунок", "Зворушення", "Регіт", "Усмішка", "Круто", "Замислився", "Шок", "Злість", "Неймовірно", "Обійми", "Сплю", "Соромлюсь", "Так", "Ні", "Любов", "Дякую", "Ідеально", "Свято", "Сяйво", "Сердечко", "Розчарування", "Котик"] :
    ["Love","Fire","Funny","Wow","Sad","Bravo",
    "Dream", "Affection", "Kiss", "Touched", "Laughing", "Smile", "Cool", "Thinking", "Shock", "Angry", "Amazed", "Hug", "Sleep", "Shy", "Yes", "No", "Love", "Thanks", "Perfect", "Party", "Sparkles", "Heart", "Heartbreak", "Cat"];
  const changing = new WeakSet();
  function describe(button, emoji, chosen) {
    button.dataset.emoji = emoji;
    button.setAttribute("aria-pressed", String(chosen));
    button.title = (chosen ? t("Прибрати реакцію","Remove reaction") : t("Реакція","React")) +
      " · " + meanings[emojis.indexOf(emoji)];
    button.setAttribute("aria-label", button.title + " " + button.textContent);
  }
  function paintReactions(row, entries, mine) {
    row.dataset.dmReaction = mine || "";
    for (const button of row.querySelectorAll(".dm-reactions [data-emoji]")) {
      describe(button, button.dataset.emoji, button.dataset.emoji === mine);
    }
    const old = row.querySelector(".bubble-reactions");
    if (!entries?.length) {
      if (old?.contains(document.activeElement)) row.querySelector(".chat-options summary")?.focus({preventScroll:true});
      return old?.remove();
    }
    const key = [mine,...entries].join("|");
    if (old?.dataset.key === key) return;
    const bar = element("span","bubble-reactions");
    bar.dataset.key = key;
    for (const item of entries) {
      const emoji = item.split(" ")[0];
      if (!emojis.includes(emoji)) continue;
      const chip = element("button","reaction-chip",item);
      chip.type = "button";
      describe(chip, emoji, mine === emoji);
      chip.onclick = () => {
        if (selectBar) return;
        react(row, emoji).catch(() => showToast(T.requestError,"error"));
      };
      bar.append(chip);
    }
    const focus = old?.contains(document.activeElement);
    if (old) old.replaceWith(bar);
    else row.querySelector(".bubble-time")?.after(bar);
    if (focus) (bar.querySelector('[aria-pressed="true"]') || bar.firstElementChild)?.focus({preventScroll:true});
  }
  async function react(row, emoji, quick = false) {
    if (!row.isConnected || changing.has(row)) return;
    changing.add(row);
    try {
      const result = await postJson(path + "/" + Number(row.id.slice(4)) + "/react",
        quick ? {emoji,active:true} : {emoji});
      if (!result.ok) throw new Error();
      if (!row.isConnected) return;
      chatPulse();
      if (!group) paintReactions(row, result.reactions, result.my_reaction);
      row.querySelector(".dm-sheet[open]")?.close();
      if (quick && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const heart = element("span","quick-heart",emoji);
        heart.setAttribute("aria-hidden","true");
        row.querySelector(".bubble").append(heart);
        setTimeout(() => heart.remove(),650);
      }
      box.dispatchEvent(new Event("chatrefresh"));
    } finally { changing.delete(row); }
  }
  for (const bar of box.querySelectorAll(".bubble-reactions")) {
    if (group) break;
    const row = bar.closest(".bubble-row");
    paintReactions(row, bar.textContent.match(/\S+ \d+/gu), row.dataset.dmReaction);
  }
  function update(m) {
    const row = document.getElementById("msg-" + m.id);
    if (!row || !box.contains(row)) {
      if (m.deleted || m.edited) box.dispatchEvent(new CustomEvent("messagechange", {detail:m}));
      return;
    }
    const content = textNode(row);
    if (m.deleted) {
      row.querySelector("dialog[open]")?.close();
      const previous = row.previousElementSibling;
      const next = row.nextElementSibling;
      row.remove();
      if (!next?.matches(".bubble-row")) {
        const day = previous?.matches(".chat-unread") ? previous.previousElementSibling : previous;
        if (previous?.matches(".chat-unread")) previous.remove();
        if (day?.matches(".chat-day")) day.remove();
      }
    } else {
      if (m.edited && content && (content.dataset.rawBody !== m.body || !row.querySelector(".msg-edited"))) {
        content.textContent = m.body;
        delete content.dataset.rawBody;
        formatBody(content);
        if (!row.querySelector(".msg-edited")) content.after(element("span","msg-edited",t("змінено","edited")));
      }
      row.dataset.pinned = m.pinned ? "1" : "0";
      if (!group) paintReactions(row, m.reactions, m.my_reaction);
      else {
        row.querySelector(".bubble-reactions")?.remove();
        if (m.reactions?.length) row.querySelector(".bubble-time").after(
          element("span","bubble-reactions",m.reactions.join("  ")));
      }
    }
    if (m.deleted || m.edited) box.dispatchEvent(new CustomEvent("messagechange", {detail:m}));
  }
  function enhanceRows() {
    for (const row of box.querySelectorAll(".bubble-row")) {
      const content = textNode(row);
      if (content && content.dataset.rawBody === undefined) formatBody(content);
      if (group && !row.querySelector(".chat-options")) row.querySelector(".bubble").append(element("span","chat-answer"));
    }
    for (const answer of box.querySelectorAll(".chat-answer")) {
      const details = element("details","chat-options");
      const summary = element("summary","","•••");
      summary.setAttribute("aria-label",T.chatActions);
      details.append(summary);
      answer.replaceWith(details);
    }
    for (const toggle of box.querySelectorAll(".chat-options summary:not([aria-haspopup])")) {
      toggle.setAttribute("aria-haspopup","dialog");
      toggle.title = T.chatActions;
      if (toggle.closest(".bubble")?.querySelector(".chat-photo,.chat-circle-video")) {
        toggle.classList.add("media-reactions");
        toggle.replaceChildren(icon("smile"));
        toggle.title = t("Реакції та дії", "Reactions and actions");
        toggle.setAttribute("aria-label",toggle.title);
      }
    }
  }
  enhanceRows();
  syncPin();
  // Preserve the return path in this tab without storing a search or message text.
  if (!group) {
    const around = Number(box.dataset.around);
    const filters = new URLSearchParams(location.search);
    const historyKey = "orysa:thread:" + thread;
    const header = document.querySelector(".conversation-head");
    const showPin = () => {
      if (header) box.parentElement.style.setProperty("--pin-top", header.offsetHeight + "px");
    };
    if (header && window.ResizeObserver) new ResizeObserver(showPin).observe(header);
    showPin();
    const contextHref = id => thread + "?around=" + id + "#msg-" + id;
    document.addEventListener("click", e => {
      const link = e.target.closest("a[href]");
      if (!link || link.origin !== location.origin || link.pathname !== thread ||
          e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const id = Number(new URLSearchParams(link.search).get("around"));
      if (Number.isSafeInteger(id) && id > 0) {
        const source = link.classList.contains("gallery-item") ? "media" :
          filters.get("q") ? "search" : filters.has("saved") ? "saved" : "reply";
        try { sessionStorage.setItem(historyKey, JSON.stringify([id,source,Date.now()])); } catch {}
      }
    }, true);
    if (!around && (filters.get("q") || filters.has("saved"))) {
      for (const row of box.querySelectorAll(".bubble-row")) {
        const link = element("a", "chat-context-link", t("До розмови","View in chat"));
        link.href = contextHref(row.id.slice(4));
        link.prepend(icon("reply"));
        row.append(link);
      }
    }
    const reading = box.dataset.reading === "1";
    const pending = Number(box.dataset.pendingId);
    const divider = box.querySelector("#unread-divider");
    if (divider) {
      // The separator counts only this opening batch. New live arrivals use
      // the existing jump button. Keep the boundary accurate after deletion.
      const initial = (divider.dataset.unreadIds || "").split(",")
        .map(id => document.getElementById("msg-" + id)).filter(Boolean);
      box.addEventListener("messagechange",e => {
        if (!e.detail?.deleted) return;
        const visible = initial.filter(row=>row.isConnected);
        if (!visible.length) return divider.remove();
        if (divider.nextElementSibling!==visible[0]) visible[0].before(divider);
        divider.querySelector("span").textContent = t("Нові повідомлення","New messages") + " · " + visible.length;
      });
    }
    if (reading || pending) {
      const nav = element("nav","chat-results unread-pages");
      window.addEventListener("pageshow", e => {
        if (e.persisted && !history.state?.chatGallery && !document.querySelector('meta[name="orysa-chat-until"]')) location.reload();
      });
      nav.setAttribute("aria-label", t("Непрочитані повідомлення","Unread messages"));
      if (pending) {
        const action = element("a","unread-open",reading && pending>around ?
          t("Читати далі","Continue reading") : t("Раніші непрочитані","Earlier unread"));
        action.href = thread+"?unread="+pending;
        action.classList.toggle("forward", reading && pending > around);
        action.prepend(icon("back"));
        action.append(element("span","unread-count",box.dataset.pendingCount));
        nav.append(action);
      }
      if (reading) {
        if (header?.querySelector(".chat-back")) header.querySelector(".chat-back").href=thread;
        const latest = element("a","unread-latest", t("До останніх","Latest"));
        latest.href = thread;
        nav.append(latest);
      }
      editor.form.prepend(nav);
      box.addEventListener("messagechange", e => {
        if (!e.detail?.deleted) return;
        if (reading) {
          // Keep reload and Back usable if the author removed this page’s cursor.
          const url = new URL(location.href);
          if (Number(url.searchParams.get("unread")) === e.detail.id) {
            const first = box.querySelector(".bubble-row:not(.mine)");
            if (first) url.searchParams.set("unread",first.id.slice(4));
            else url.searchParams.delete("unread");
            history.replaceState(history.state,"",url);
          }
        }
        if (pending && e.detail.id === pending) {
          // The old cursor was removed elsewhere. Refresh on the next tap.
          const action=nav.querySelector(".unread-open");
          action.textContent=t("Оновити чат","Refresh chat");
          action.href=thread;
        }
      });
    }
    if (reading || divider) {
      // At the end of a long batch, offer a return path without another floating control.
      const start = element("button","history-step unread-top",
        reading ? t("На початок","Back to top") : t("До першого нового","First new message"));
      start.type = "button";
      start.prepend(icon("back"));
      start.hidden = true;
      box.after(start);
      const target = () => divider?.isConnected ? divider : reading ? box.querySelector(".bubble-row") : null;
      const inset = () => Math.max(header?.getBoundingClientRect().bottom || 0,
        document.querySelector(".pinned-banner")?.getBoundingClientRect().bottom || 0) + 12;
      const fit = () => {
        const item = target();
        const height = innerHeight - inset() - editor.form.offsetHeight;
        start.hidden = !item || box.getBoundingClientRect().bottom - item.getBoundingClientRect().top <= height;
      };
      start.onclick = () => {
        const item = target();
        if (!item) return;
        item.tabIndex = -1;
        item.focus({preventScroll:true});
        const behavior = matchMedia("(prefers-reduced-motion:reduce)").matches ? "instant" : "smooth";
        window.scrollBy({top:item.getBoundingClientRect().top - inset(),behavior});
      };
      if (window.ResizeObserver) {
        const resize = new ResizeObserver(fit);
        resize.observe(box);
        resize.observe(editor.form);
      }
      window.addEventListener("resize",fit);
      box.addEventListener("messagechange",fit);
      fit();
    }
    if (around && !reading) {
      const bar = element("nav","chat-results history-actions");
      bar.setAttribute("aria-label",t("Історія чату","Chat history"));
      let source = history.state?.fromChat;
      try {
        const [id,kind,time] = JSON.parse(sessionStorage.getItem(historyKey) || "[]");
        sessionStorage.removeItem(historyKey);
        if (id === around && Date.now()-time < 30000 && history.length > 1) {
          source = kind;
          history.replaceState({...history.state,fromChat:kind}, "");
        }
      } catch {}
      const label = source === "media" ? t("До медіа","Media") :
        source === "search" ? t("До пошуку","Search") :
        source === "saved" ? t("До збережених","Saved") : t("Назад","Back");
      const back = element("a","history-back", label);
      back.prepend(icon("back"));
      const latest = element("a","history-latest",t("До нових","Latest"));
      latest.href = back.href = thread;
      const headerBack = header?.querySelector(".chat-back");
      if (headerBack) headerBack.href = thread;
      if (source) {
        for (const button of [back,headerBack]) button?.addEventListener("click", e => {
          if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
          e.preventDefault();
          history.back();
        });
      }
      const jump = element("button","history-locate");
      jump.type = "button";
      jump.setAttribute("aria-label", t("Показати знайдене повідомлення","Locate selected message"));
      jump.append(icon("search"));
      bar.append(back,jump,latest);
      editor.form.prepend(bar);
      const selected = document.getElementById("msg-" + around);
      function locate() {
        if (!selected?.isConnected) return;
        const top = Math.max(header?.getBoundingClientRect().bottom || 0,
          document.querySelector(".pinned-banner")?.getBoundingClientRect().bottom || 0);
        const bottom = Math.min(editor.form.getBoundingClientRect().top,innerHeight);
        const rect = selected.getBoundingClientRect();
        const room = Math.max(0,bottom-top-20);
        window.scrollBy({top:rect.top-top-10-Math.max(0,room-rect.height)/2,behavior:"instant"});
        selected.classList.add("history-focus");
      }
      jump.onclick = locate;
      window.addEventListener("pageshow", e => {
        if (e.persisted || performance.getEntriesByType("navigation")[0]?.type === "back_forward") return;
        requestAnimationFrame(locate);
      }, {once:true});
      box.addEventListener("messagechange", e => {
        if (e.detail?.id === around && e.detail.deleted) {
          jump.disabled = true;
          showToast(t("Повідомлення видалено","Message deleted"));
        }
      });
      for (const [key,title] of [["earlier",t("Раніше","Earlier")],["later",t("Пізніше","Later")]]) {
        if (!box.dataset[key]) continue;
        const step = element("a","history-step",title);
        step.href = contextHref(box.dataset[key]);
        if (key === "earlier") box.before(step);
        else box.after(step);
      }
    }
  }
  const query = (new URLSearchParams(location.search).get("q") || "").trim().slice(0,100);
  if (query) {
    const field = tools?.querySelector('.chat-search input[name=q]');
    if (field) field.value = query;
    const results = Array.from(box.querySelectorAll(":scope > .bubble-row"));
    // Match literal text only. Do not reveal spoiler contents or change raw quotes.
    const pattern = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"),"giu");
    for (const row of results) {
      const content = textNode(row);
      if (!content) continue;
      const walker = document.createTreeWalker(content,NodeFilter.SHOW_TEXT);
      const nodes = [];
      while (walker.nextNode()) if (!walker.currentNode.parentElement.closest("button")) nodes.push(walker.currentNode);
      for (const node of nodes) {
        const text = node.data;
        const parts = document.createDocumentFragment();
        let start = 0;
        for (const match of text.matchAll(pattern)) {
          parts.append(text.slice(start,match.index),element("mark","chat-match",match[0]));
          start = match.index + match[0].length;
        }
        if (start) {
          parts.append(text.slice(start));
          node.replaceWith(parts);
        }
      }
    }
    const bar = element("div","chat-results");
    const find = element("button","chat-term",query);
    find.type = "button";
    find.setAttribute("aria-label",t("Змінити пошук","Edit search") + " · " + query);
    find.onclick = () => {
      if (!field) return;
      field.value = query;
      tools.showModal();
      field.focus();
      field.select();
    };
    const count = element("span","chat-position");
    count.setAttribute("role","status");
    const exit = element("a","chat-results-close","×");
    exit.href = thread + (topic ? "?topic="+topic : "");
    exit.setAttribute("aria-label",t("Закрити пошук","Close search"));
    let current = results.length - 1;
    function step(delta, label, arrow) {
      const button = element("button","chat-step",arrow);
      button.type = "button";
      button.setAttribute("aria-label",label);
      button.onclick = () => choose(current+delta,true);
      return button;
    }
    const previous = step(-1,t("Попередній збіг","Previous match"),"↑");
    const next = step(1,t("Наступний збіг","Next match"),"↓");
    function choose(index, scroll) {
      results[current]?.classList.remove("match-current");
      current = index;
      const row = results[current];
      row?.classList.add("match-current");
      count.textContent = row ? (current+1)+" / "+results.length : t("Збігів немає","No matches");
      previous.disabled = current <= 0;
      next.disabled = current >= results.length-1;
      if (scroll && row) {
        const target = row.querySelector("mark") || row;
        const top = document.querySelector(".conversation-head").getBoundingClientRect().bottom;
        const bottom = bar.getBoundingClientRect().top;
        const rect = target.getBoundingClientRect();
        window.scrollBy({top:rect.top + Math.min(44,rect.height)/2 - (top+bottom)/2,behavior:"instant"});
      }
    }
    bar.append(find,count,previous,next,exit);
    editor.form.prepend(bar);
    const summary = box.parentElement.querySelector(":scope > p.muted[role=status]");
    if (summary) summary.hidden = true;
    const fromHash = results.findIndex(row => "#"+row.id === location.hash);
    choose(fromHash >= 0 ? fromHash : current,false);
    window.addEventListener("pageshow", e => {
      if (!e.persisted && performance.getEntriesByType("navigation")[0]?.type !== "back_forward") {
        requestAnimationFrame(() => choose(current,true));
      }
    },{once:true});
  }

  box.addEventListener("chatack", () => {
    enhanceRows();
  });
  box.addEventListener("chatupdate", ({detail}) => {
    enhanceRows();
    for (const item of detail.messages || []) update(item);
    for (const item of detail.changes || []) update(item);
    if (detail.group || detail.messages?.length || detail.changes?.length) syncPin(detail.changes);
  });

  // Keep reactions next to the selected message, including photos and clips.
  function anchorActions(dialog, bubble, message) {
    // Keep text inside the modal layer. Moving the source can clip it
    // against the scrolling conversation when the keyboard collapses.
    const controls = dialog.querySelector(".bubble-actions");
    const preview=message ? element("div","dm-text-preview",message) : null;
    if(preview){
      preview.dir="auto";
      preview.classList.toggle("is-own",bubble.closest(".bubble-row").classList.contains("mine"));
      dialog.append(preview);
      dialog.classList.add("dm-text-mode");
    }
    const viewport = window.visualViewport;
    function place() {
      if (!dialog.open || !dialog.classList.contains("dm-popover")) return;
      const rect = bubble.getBoundingClientRect();
      // Recover the resting centre even halfway through the opening transition.
      const offset = getComputedStyle(bubble).translate.split(" ").map(parseFloat);
      const cx = rect.left+rect.width/2-(offset[0]||0);
      const cy = rect.top+rect.height/2-(offset[1]||0);
      const style = getComputedStyle(dialog);
      const gap = side => 10 + (parseFloat(style.getPropertyValue("--dm-safe-" + side)) || 0);
      const vx = viewport?.offsetLeft || 0, vy = viewport?.offsetTop || 0;
      const left = vx + gap("left");
      let top = vy + gap("top");
      const right = vx + (viewport?.width || innerWidth) - gap("right");
      let bottom = vy + (viewport?.height || innerHeight) - gap("bottom");
      const header = document.querySelector(".conversation-head")?.getBoundingClientRect();
      const composer = document.querySelector(".message-form")?.getBoundingClientRect();
      if (header && composer) {
        const chatTop = Math.max(top,header.bottom+4);
        const chatBottom = Math.min(bottom,composer.top-4);
        // During keyboard transitions the layout and visual viewports can
        // temporarily disagree. Use the intersection only if it still fits.
        if (chatBottom-chatTop > 300) {
          top = chatTop;
          bottom = chatBottom;
        }
      }
      const expanded = dialog.classList.contains("dm-actions-open");
      const clamp = (n,min,max) => Math.max(min, Math.min(max,n));
      const room = Math.max(1,bottom-top);
      dialog.style.maxHeight = room+"px";
      dialog.style.maxWidth = (right-left)+"px";
      dialog.style.setProperty("--rail-room",room+"px");
      dialog.style.left = left+"px";
      dialog.style.transformOrigin = "left center";
      // Text and controls must both lie inside the native dialog. Keeping
      // a preview outside a narrow rail relies on overflow painting and
      // makes the entire message disappear if the modal layer is clipped.
      const minX=left+controls.offsetWidth+10, maxX=right-6;
      const available=Math.max(1,maxX-minX);
      if(preview){
        dialog.style.top=top+"px";
        const menu=dialog.querySelector(".dm-extra");
        let reserve=0;
        if(expanded&&menu){
          menu.style.width=Math.min(236,available)+"px";
          reserve=Math.min(menu.scrollHeight+2,room*.52);
        }
        const limit=Math.max(1,room-reserve-12);
        preview.style.maxWidth=available+"px";
        preview.style.maxHeight=limit+"px";
        const start=clamp(room*.39-preview.offsetHeight/2,0,limit-preview.offsetHeight);
        preview.style.left=(minX-left)+"px";
        preview.style.top=start+"px";
        if(expanded&&menu){
          const menuTop=start+preview.offsetHeight+8;
          menu.style.left=(minX-left)+"px";
          menu.style.top=menuTop+"px";
          menu.style.maxHeight=Math.max(1,room-menuTop)+"px";
        }
        return;
      }
      dialog.style.top=(top+(room-dialog.offsetHeight)/2)+"px";
      const zoom=Math.min(1,available/Math.max(1,bubble.offsetWidth));
      const halfY=Math.min(room/2,bubble.offsetHeight*zoom/2);
      const x=minX+bubble.offsetWidth*zoom/2;
      let y=clamp(top+room*.39,top+halfY,bottom-halfY);
      if (expanded) {
        const menu=dialog.querySelector(".dm-extra");
        menu.style.width=Math.min(236,available)+"px";
        const needed=Math.min(menu.scrollHeight+2,room*.54);
        y=Math.max(top+halfY,Math.min(y,bottom-needed-halfY-10));
        const start=Math.min(y+halfY+10,bottom-needed);
        menu.style.maxHeight=(bottom-start)+"px";
        menu.style.left=minX+"px";
        menu.style.top=start+"px";
      }
      bubble.style.setProperty("--focus-shift",(x-cx)+"px "+(y-cy)+"px");
      bubble.style.setProperty("--focus-zoom",String(zoom));
      bubble.classList.add("dm-focused");
    }
    const observer = window.ResizeObserver && new ResizeObserver(place);
    const edgeObserver = new MutationObserver(place);
    edgeObserver.observe(dialog,{attributes:true,attributeFilter:["class"]});
    observer?.observe(dialog);
    observer?.observe(bubble);
    observer?.observe(controls);
    if (preview) observer?.observe(preview);
    window.addEventListener("resize",place);
    viewport?.addEventListener("resize",place);
    viewport?.addEventListener("scroll",place);
    function release() {
      observer?.disconnect();
      edgeObserver.disconnect();
      preview?.remove();
      dialog.classList.remove("dm-text-mode");
      bubble.classList.remove("dm-focused");
      bubble.style.removeProperty("--focus-shift");
      bubble.style.removeProperty("--focus-zoom");
      window.removeEventListener("resize",place);
      viewport?.removeEventListener("resize",place);
      viewport?.removeEventListener("scroll",place);
      dialog.classList.remove("dm-popover","dm-actions-open","dm-vertical");
      dialog.removeAttribute("style");
    }
    dialog.addEventListener("close",release,{once:true});
    place();
    return release;
  }

  // Let WebKit handle momentum and cancellation. Scroll never sends a reaction.
  function reactionWheel(strip) {
    let frame=0;
    function draw() {
      frame=0;
      const center=strip.scrollTop+strip.clientHeight/2;
      const buttons=Array.from(strip.children);
      const distances=buttons.map(b=>Math.abs(b.offsetTop+b.offsetHeight/2-center)/48);
      buttons.forEach((b,i)=>{
        const distance=Math.min(1,distances[i]/3);
        b.style.setProperty("--wheel-scale",1.09-distance*.31);
        b.style.opacity=1-distance*.48;
      });
    }
    function schedule() { if(!frame) frame=requestAnimationFrame(draw); }
    strip.addEventListener("scroll",schedule,{passive:true});
    const resize=new ResizeObserver(schedule);
    resize.observe(strip);
    strip.closest("dialog").addEventListener("close",()=>{
      resize.disconnect();
      cancelAnimationFrame(frame);
    },{once:true});
    schedule();
  }

  async function chooseDelete(rows) {
    if (group) {
      const prompt = t("Видалити повідомлення для всіх учасників?","Delete for everyone in this chat?");
      return await confirmSheet(prompt, t("Видалити","Delete")) ? "both" : null;
    }
    const canDeleteBoth = rows.every(row => row.matches(".mine"));
    const prompt = rows.length === 1
      ? t("Видалити повідомлення?", "Delete this message?")
      : t("Видалити вибрані повідомлення?", "Delete the selected messages?");
    return new Promise(resolve => {
      const sheet = element("dialog", "confirm-sheet dm-delete");
      const actions = element("div","confirm-sheet-row");
      sheet.setAttribute("aria-label", prompt);
      sheet.append(element("strong","",prompt));
      if (!canDeleteBoth) sheet.append(element("p","",
        t("У співрозмовника все залишиться.", "The other person will keep their copy.")));
      sheet.append(actions);
      function finish(scope) {
        if (!sheet.isConnected) return;
        document.removeEventListener("orysa:chat-locked", dismiss);
        box.removeEventListener("chatdenied", dismiss);
        window.removeEventListener("pagehide", dismiss);
        sheet.close();
        sheet.remove();
        resolve(scope);
      }
      const dismiss = () => finish(null);
      function choice(scope, label, style) {
        const button = element("button","btn " + style,label);
        button.type = "button";
        if (scope) button.dataset.scope = scope;
        button.onclick = () => finish(scope);
        actions.append(button);
        return button;
      }
      choice("me",t("Видалити для себе","Delete for me"),"btn-secondary");
      if (canDeleteBoth) choice("both",t("Видалити для обох","Delete for both"),"btn-primary");
      const cancel = choice(null,T.cancel,"btn-secondary");
      document.addEventListener("orysa:chat-locked", dismiss);
      box.addEventListener("chatdenied", dismiss);
      window.addEventListener("pagehide", dismiss);
      sheet.addEventListener("cancel", e => { e.preventDefault(); dismiss(); });
      sheet.addEventListener("click", e => { if (e.target === sheet && outsidePanel(sheet,e)) dismiss(); });
      document.body.append(sheet);
      sheet.showModal();
      cancel.focus({preventScroll:true});
    });
  }
  function removeMessage(id) {
    const change = {id,deleted:true};
    update(change);
    syncPin([change]);
  }
  function forwardedNotice(destination) {
    const open = element("a","dm-open-forward",t("Відкрити","Open"));
    open.href = destination.pathname;
    open.setAttribute("aria-label",t("Відкрити чат із пересланим повідомленням","Open chat with forwarded message"));
    showToast(t("Переслано", "Forwarded"), null, open);
  }
  function forwardSource(row) {
    return {kind:group ? "group" : "direct", id:Number(row.id.slice(4))};
  }
  // Keep rich messages intact, including any player already running.
  // The original URL is still needed for copy, edit and forward.
  function reactionContent(row) {
    const text=textNode(row);
    const card=row.querySelector(".music-card");
    const rich=card||row.querySelector(".pair-invite,.pair-station-link,.world-invite,.chat-file,.voice-note,audio,video,img.chat-photo");
    if(rich){
      const label=card?.querySelector("strong")?.textContent ||
        row.querySelector(".pair-invite,.pair-station-link")?.textContent ||
        row.querySelector(".chat-circle-video")?.getAttribute("aria-label") ||
        (row.querySelector("img.chat-photo") ? t("Фото","Photo") : t("Повідомлення","Message"));
      return {label,preview:""};
    }
    const preview=chatExcerpt(text);
    return {label:preview||t("Повідомлення","Message"),preview};
  }
  // A modal opened during a touch gesture must also stop any touch that
  // started on the message list, including a second finger on iOS WebKit.
  function lockReactionBackground(dialog) {
    const root = document.scrollingElement;
    const positions = [root, box].filter(Boolean).map(node => ({
      node, x:node.scrollLeft, y:node.scrollTop
    }));
    function restore() {
      if (!dialog.open) return;
      for (const {node,x,y} of positions) {
        const top = Math.min(y, Math.max(0,node.scrollHeight-node.clientHeight));
        if (Math.abs(node.scrollTop-top)>1) node.scrollTop=top;
        if (Math.abs(node.scrollLeft-x)>1) node.scrollLeft=x;
      }
    }
    function insideScroller(target) {
      for (let el=target instanceof Element ? target : target?.parentElement;
           el && dialog.contains(el); el=el.parentElement) {
        if (el.scrollHeight>el.clientHeight+1 &&
            /auto|scroll/.test(getComputedStyle(el).overflowY)) return true;
        if (el===dialog) break;
      }
      return false;
    }
    function touch(event) {
      if (dialog.open && (event.touches.length!==1 || !insideScroller(event.target)) && event.cancelable)
        event.preventDefault();
    }
    function wheel(event) {
      if (dialog.open && !insideScroller(event.target) && event.cancelable) event.preventDefault();
    }
    function cleanup() {
      document.removeEventListener("touchmove",touch,true);
      document.removeEventListener("wheel",wheel,true);
      window.removeEventListener("scroll",restore);
      box.removeEventListener("scroll",restore);
      window.removeEventListener("pagehide",cleanup);
      observer.disconnect();
    }
    const observer = new MutationObserver(() => {
      if (!dialog.isConnected || !dialog.open) cleanup();
    });
    observer.observe(box,{childList:true,subtree:true});
    document.addEventListener("touchmove",touch,{capture:true,passive:false});
    document.addEventListener("wheel",wheel,{capture:true,passive:false});
    window.addEventListener("scroll",restore,{passive:true});
    box.addEventListener("scroll",restore,{passive:true});
    window.addEventListener("pagehide",cleanup,{once:true});
    dialog.addEventListener("close",cleanup,{once:true});
    return {restore,cleanup};
  }
  function openCommands(row, touchX) {
    const options = row.querySelector(".chat-options");
    if (!options || options.open) return;
    const id = Number(row.id.slice(4)), mine = row.matches(".mine");
    const original = textNode(row)?.dataset.rawBody;
    const contentView = reactionContent(row);
    const dialog = element("dialog","dm-sheet dm-popover");
    dialog.setAttribute("aria-label", T.chatActions);
    const head = element("div","dm-sheet-head");
    const close = makeButton("","close");
    close.setAttribute("aria-label", T.cancel);
    close.onclick = () => dialog.close();
    const title = element("strong","",contentView.label);
    head.append(title, close);
    const list = element("div","bubble-actions");
    const quick = element("div","dm-quick");
    const extra = element("div","dm-extra");
    const more = makeButton("","more");
    more.classList.add("dm-more");
    more.textContent="+";
    more.title = t("Ще","More");
    more.setAttribute("aria-label",more.title);
    function expand(value) {
      dialog.classList.toggle("dm-actions-open",value);
      more.setAttribute("aria-expanded",String(value));
      more.setAttribute("aria-label",value?t("Назад","Back"):more.title);
      extra.scrollTop=0;
      if (!value) more.focus({preventScroll:true});
    }
    more.onclick=()=>expand(!dialog.classList.contains("dm-actions-open"));
    more.setAttribute("aria-expanded","false");
    dialog.addEventListener("cancel",e=>{
      if (!dialog.classList.contains("dm-actions-open")) return;
      e.preventDefault();
      expand(false);
    });
    const error = element("div","dm-error");
    error.setAttribute("role","alert");
    dialog.append(head, list, error);
    options.querySelector(".bubble-actions")?.remove();
    options.append(dialog);
    options.open = true;
    dialog.addEventListener("close", () => {
      options.open = false;
      dialog.remove();
    }, {once:true});
    dialog.addEventListener("click", event => {
      if (event.target === dialog && (dialog.classList.contains("dm-text-mode") || outsidePanel(dialog,event))) dialog.close();
    });
    async function run(action) {
      if (dialog.hasAttribute("aria-busy")) return;
      dialog.setAttribute("aria-busy","true");
      error.textContent = "";
      try { await action(); }
      catch (err) {
        if (dialog.open) error.textContent = err.rejected ? err.message : T.requestError;
      } finally { dialog.removeAttribute("aria-busy"); }
    }
    async function change(action, data = {}) {
      const result = await postJson(path + "/" + id + "/" + action, data);
      if (!result.ok) throw new Error(T.requestError);
      dialog.close();
      if (!group && action === "delete") removeMessage(id);
      if (action === "save") {
        row.dataset.saved = result.saved ? "1" : "0";
        if (!result.saved && document.querySelector(".saved-return")) return location.reload();
        showToast(result.saved ? t("Збережено","Saved") : t("Прибрано зі збережених","Removed from saved"));
      } else {
        box.dispatchEvent(new Event("chatrefresh"));
      }
    }
    function command(name, label, handler) {
      const button = makeButton(label, name === "delete-me" ? "delete" : name);
      button.dataset.command = name;
      button.onclick = () => run(handler);
      if (!original && name === "save" && row.dataset.saved === "1") {
        button.setAttribute("aria-label",label);
        button.replaceChildren(icon("save"), t("Збережено","Saved"));
      }
      const primary = name === (original ? "copy" : "save");
      (primary ? quick : extra).append(button);
    }
    function formView(label, control, submit, ...fields) {
      release();
      title.textContent = label;
      const form = element("form","dm-action-form");
      const done = makeButton(label);
      done.type = "submit";
      control.setAttribute("aria-label",label);
      form.append(...fields,control,done);
      form.onsubmit = event => { event.preventDefault(); run(submit); };
      list.replaceChildren(form);
      control.focus();
    }
    const reactions = element("div","dm-reactions");

    for (const emoji of emojis) {
      const button = makeButton(emoji);
      if (!group) describe(button, emoji, row.dataset.dmReaction === emoji);
      else button.setAttribute("aria-label",meanings[emojis.indexOf(emoji)]);
      button.onclick = () => run(async () => {
        const from=button.getBoundingClientRect();
        const adding=button.getAttribute("aria-pressed")!=="true";
        if (group) { await change("react",{emoji}); chatPulse(); }
        else await react(row, emoji);
        const duration=window.orysaCueTime?.(window.orysaMotion?.duration.flight ?? 320) ?? (matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 320);
        if (!adding || !row.isConnected || !duration) return;
        const to=(row.querySelector(".reaction-chip") || row.querySelector(".bubble")).getBoundingClientRect();
        const flight=element("span","dm-flight",emoji);
        flight.setAttribute("aria-hidden","true");
        document.body.append(flight);
        const arc=(x,y,k)=>"translate("+x+"px,"+y+"px) scale("+k+")";
        const lift=Math.min(46,Math.hypot(to.left-from.left,to.top-from.top)*.22);
        const landing=row.querySelector(".reaction-chip[aria-pressed=true]");
        const trip=window.orysaMotion?.cue(flight,[{transform:arc(from.left,from.top,1)},
          {transform:arc((from.left+to.left)/2,Math.max(0,(from.top+to.top)/2-lift),1.16),offset:.46},
          {transform:arc(to.left,to.top,.56),opacity:0}],"flight");
        if(!trip){ flight.remove(); return; }
        trip.finished.then(()=>{
          flight.remove();
          window.orysaMotion?.cue(landing,[{opacity:.52},{opacity:1}],"reaction");
        },()=>flight.remove());
      });
      reactions.append(button);
    }
    const reply = element("a","dm-item",T.chatReply);
    reply.prepend(icon("reply"));
    reply.href = "?reply=" + id + "#reply-box";
    reply.onclick = () => dialog.close();
    if(row.querySelector(".note-disc"))dialog.classList.add("circle-actions");
    const rail = element("div","dm-rail");
    rail.append(reactions);
    list.append(rail,quick,extra);
    if (!readOnly) quick.append(reply);
    if (original) {
      command("copy", t("Копіювати","Copy"), async () => {
        try {
          await navigator.clipboard.writeText(original);
          dialog.close();
          showToast(t("Скопійовано","Copied"));
        } catch {
          const field = element("textarea","dm-manual-copy");
          field.readOnly = true;
          field.value = original;
          title.textContent = t("Скопіюйте виділений текст","Copy the selected text");
          release();
          list.replaceChildren(field);
          field.focus();
          field.select();
        }
      });
      command("forward",t("Переслати","Forward"),async () => {
        const roster = element("div","dm-roster");
        const destinations = (await inbox()).filter(a => a.pathname !== thread && a.dataset.reader !== "1");
        const field = filterPeople(roster);
        title.textContent = t("Переслати текст","Forward text");
        for (const source of destinations) {
          const button = contact(source);
          const key = newMessageId();
          button.onclick = () => run(async () => {
            if (!await confirmSheet(t("Переслати текст із підписом автора до чату з ","Forward text with attribution to ") +
                source.querySelector(".author-name").textContent.trim() + "?", t("Переслати","Forward"))) return;
            if (textNode(row)?.dataset.rawBody !== original || !row.isConnected) throw new Error();
            const target = source.pathname + (source.pathname.startsWith("/chats/") ? "/messages" : "");
            const result = await postJson(target, {body:original,client_message_id:key,forward_from:forwardSource(row)});
            if (!result.ok || !result.id) throw new Error();
            dialog.close();
            forwardedNotice(source);
          });
          roster.append(button);
        }
        if (!destinations.length) roster.replaceChildren(element("span","muted",t("Немає інших чатів","No other chats")));
        release();
        list.replaceChildren(roster);
        field.focus();
      });
    }
    const isSaved = row.dataset.saved === "1";
    command("save",isSaved ? t("Прибрати зі збережених","Unsave") : t("Зберегти","Save"),
      () => change("save",{saved:!isSaved}));
    if (!group || box.dataset.owner === "1") command("pin",row.dataset.pinned === "1" ? t("Відкріпити","Unpin") : t("Закріпити","Pin"),
      () => change("pin"));
    if (!readOnly) command("select", t("Обрати","Select"), () => {
      dialog.close();
      enterSelect(row);
    });
    if (mine && original && !readOnly && !row.matches(".duel-row,.four-row,.ob-row") && !row.querySelector(".forwarded-from")) {
      command("edit", t("Редагувати","Edit"), () => {
        const edit = element("textarea","");
        edit.value = original;
        edit.required = true;
        edit.maxLength = editor.maxLength;
        formView(t("Зберегти зміни","Save changes"),edit,() => change("edit",{body:edit.value}));
        setupFormat(edit);
      });
    }
    if (!group || mine || box.dataset.owner === "1") {
      const label = group ? t("Видалити для всіх","Delete for everyone")
        : mine ? t("Видалити","Delete") : t("Видалити для себе","Delete for me");
      command(group || mine ? "delete" : "delete-me", label, async () => {
        const scope = await chooseDelete([row]);
        if (scope && row.isConnected) await change("delete",group ? {} : {scope});
      });
    }
    rail.append(more);
    const select=extra.querySelector('[data-command="select"]');
    if(select) extra.append(select);
    dialog.classList.add("dm-vertical");
    dialog.tabIndex=-1;
    dialog.setAttribute("autofocus","");
    for (const item of quick.children) {
      item.title=item.textContent.trim();
      item.setAttribute("aria-label",item.title);
    }
    const scrollLock = lockReactionBackground(dialog);
    try { dialog.showModal(); }
    catch (error) { scrollLock.cleanup(); throw error; }
    scrollLock.restore();
    const release = anchorActions(dialog,row.querySelector(".bubble"),contentView.preview);
    reactionWheel(reactions);
  }
  // Множинний вибір повідомлень: у цьому режимі тапи по бульбашках лише
  // позначають рядки, а панель знизу діє на всі позначені одразу —
  // копіювати тексти, переслати їх в інший чат або видалити.
  let selectBar = null;
  function selectedRows() {
    return [...box.querySelectorAll(".bubble-row.msg-selected")];
  }
  function selectTexts(rows) {
    return rows.map(row => textNode(row)?.dataset.rawBody).filter(Boolean);
  }
  function exitSelect() {
    selectBar?.remove();
    selectBar = null;
    box.classList.remove("msg-selecting");
    for (const row of selectedRows()) row.classList.remove("msg-selected");
    box.querySelectorAll(".msg-check").forEach(mark => mark.remove());
  }
  function syncSelectBar() {
    if (!selectBar) return;
    const rows = selectedRows();
    selectBar.querySelector(".msg-select-count").textContent =
      t("Вибрано: ", "Selected: ") + rows.length;
    // Never silently omit photos or voice notes from a mixed selection.
    const hasTexts = rows.length > 0 && selectTexts(rows).length === rows.length;
    selectBar.querySelector('[data-act="copy"]').disabled = !hasTexts;
    selectBar.querySelector('[data-act="forward"]').disabled = !hasTexts;
    selectBar.querySelector('[data-act="delete"]').disabled =
      !rows.length || (!!group && box.dataset.owner !== "1" && rows.some(row => !row.matches(".mine")));
  }
  function toggleSelect(row) {
    row.classList.toggle("msg-selected");
    syncSelectBar();
  }
  function enterSelect(firstRow) {
    if (selectBar) return toggleSelect(firstRow);
    box.classList.add("msg-selecting");
    for (const row of box.querySelectorAll(".bubble-row")) {
      if (!row.querySelector(".msg-check")) row.append(element("span", "msg-check", "✓"));
    }
    selectBar = element("div", "msg-select-bar");
    const count = element("span", "msg-select-count");
    count.setAttribute("role","status");
    selectBar.append(count);
    for (const [act, label] of [
      ["copy", t("Копіювати", "Copy")],
      ["forward", t("Переслати", "Forward")],
      ["delete", t("Видалити", "Delete")],
      ["cancel", t("Скасувати", "Cancel")],
    ]) {
      const button = element("button", "btn btn-secondary", label);
      button.type = "button";
      button.dataset.act = act;
      button.title = label;
      button.setAttribute("aria-label",label);
      button.replaceChildren(icon(act === "cancel" ? "close" : act));
      button.addEventListener("click", () => selectAction(act));
      selectBar.append(button);
    }
    const form = document.querySelector(".message-form");
    (form || box).before(selectBar);
    toggleSelect(firstRow);
  }
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && selectBar && !document.querySelector("dialog[open]")) exitSelect();
  });
  async function selectAction(act) {
    const rows = selectedRows();
    if (act === "cancel") return exitSelect();
    const texts = selectTexts(rows);
    if (act === "copy") {
      if (!texts.length) return;
      try {
        await navigator.clipboard.writeText(texts.join("\n"));
        showToast(t("Скопійовано", "Copied"));
        exitSelect();
      } catch { showToast(T.requestError, "error"); }
      return;
    }
    if (act === "delete") {
      if (!rows.length || selectBar.querySelector('[data-act="delete"]').disabled) return;
      const scope = await chooseDelete(rows);
      if (!scope) return;
      exitSelect();
      let failed = false;
      for (const row of rows) {
        try {
          const id = Number(row.id.slice(4));
          const result = await postJson(path + "/" + id + "/delete", group ? {} : {scope});
          if (!result.ok) failed = true;
          else if (!group) removeMessage(id);
        } catch { failed = true; }
      }
      box.dispatchEvent(new Event("chatrefresh"));
      showToast(failed ? T.requestError : t("Видалено", "Deleted"), failed ? "error" : undefined);
      return;
    }
    if (act === "forward") {
      if (!texts.length || texts.length !== rows.length) return;
      const dialog = element("dialog", "dm-sheet");
      dialog.setAttribute("aria-label", t("Переслати", "Forward"));
      const head = element("div", "dm-sheet-head");
      const title = element("strong", "", t("Переслати вибрані", "Forward selected"));
      const close = makeButton("", "close");
      close.setAttribute("aria-label", T.cancel);
      close.onclick = () => dialog.close();
      head.append(title, close);
      const roster = element("div", "dm-roster");
      const feedback = element("div","dm-error");
      feedback.setAttribute("role","status");
      dialog.append(head,feedback,roster);
      document.body.append(dialog);
      dialog.addEventListener("click", event => {
        if (event.target === dialog && !dialog.hasAttribute("aria-busy")) dialog.close();
      });
      dialog.addEventListener("close", () => dialog.remove(), { once: true });
      dialog.addEventListener("cancel", e => { if (dialog.hasAttribute("aria-busy")) e.preventDefault(); });
      let destinations = [];
      try {
        destinations = (await inbox()).filter(a => a.pathname !== thread && a.dataset.reader !== "1");
      } catch {
        showToast(T.requestError, "error");
        return dialog.remove();
      }
      const field = filterPeople(roster);
      for (const source of destinations) {
        const button = contact(source);
        // Keep each original author and reuse the receipt after a partial upload.
        const keys = [];
        let done = 0;
        button.onclick = async () => {
          if (dialog.hasAttribute("aria-busy")) return;
          if (!await confirmSheet(t("Переслати вибрані з іменами авторів до чату з ", "Forward selected with attribution to ") +
              source.querySelector(".author-name").textContent.trim() + "?",
              t("Переслати", "Forward"))) return;
          const target = source.pathname + (source.pathname.startsWith("/chats/") ? "/messages" : "");
          dialog.setAttribute("aria-busy","true");
          close.disabled = true;
          try {
            for (; done < texts.length; done++) {
              if (rows.some((row,i) => !row.isConnected || textNode(row)?.dataset.rawBody !== texts[i])) throw new Error();
              feedback.textContent = t("Надсилання… ", "Sending… ") + (done+1) + " / " + texts.length;
              keys[done] ??= newMessageId();
              const result = await postJson(target, {body:texts[done],client_message_id:keys[done],
                forward_from:forwardSource(rows[done])},AbortSignal.timeout(30000));
              if (!result.ok || !result.id) throw new Error();
            }
            dialog.close();
            exitSelect();
            forwardedNotice(source);
          } catch (error) {
            feedback.textContent = error.rejected ? error.message :
              t("Не вдалося підтвердити пересилання. Виберіть той самий чат, щоб повторити.",
                "Forwarding unconfirmed. Select the same chat to retry.");
          } finally {
            dialog.removeAttribute("aria-busy");
            close.disabled = false;
          }
        };
        roster.append(button);
      }
      if (!destinations.length) {
        roster.replaceChildren(element("span", "muted", t("Немає інших чатів", "No other chats")));
      }
      dialog.showModal();
      field.focus();
    }
  }
  box.addEventListener("chatupdate", () => {
    if (!selectBar) return;
    for (const row of box.querySelectorAll(".bubble-row")) {
      if (row.isConnected && !row.querySelector(".msg-check")) {
        row.append(element("span", "msg-check", "✓"));
      }
    }
    syncSelectBar();
  });

  // Resolve a gesture before opening the viewer or playing a clip. Keep
  // native inputs, links, playback speed, scrubbing and the menu independent.
  let first, press, handled;
  function surface(target) {
    const bubble = target.closest(".bubble");
    if (!bubble || !box.contains(bubble) || target.closest("dialog")) return;
    const row = bubble.closest(".bubble-row");
    // Reserve board play surfaces and destructive controls for the game.
    // Card headers and launchers share the normal long-press menu, but
    // their ordinary tap must reach the game's own handler exactly once.
    const game = target.closest(".duel-card,.four-card,.ob-panel");
    if (game) {
      if (target.closest(".ob-stop,.ob-note,.ob-again") ||
          (target.closest(".ob-body") && !target.closest(".ob-open"))) return;
      return {row,game};
    }
    const media = target.closest("img.chat-photo,.note-disc .note-playback") ||
      target.closest("a.chat-photo-link")?.querySelector("img.chat-photo");
    if (!media && target.closest("a,button,form,dialog,select,audio,video,input,img,.voice-note,.note-controls")) return;
    return {row,media,menu:target.closest("summary")};
  }
  function clearTap() {
    clearTimeout(first?.timer);
    first = null;
  }
  function reset() {
    clearTimeout(press?.timer);
    press = null;
    clearTap();
  }
  function showMenu(row, touchX) {
    if (!row.isConnected || selectBar || document.hidden || document.querySelector("dialog[open]")) return;
    window.getSelection()?.removeAllRanges();
    row.querySelector(".chat-circle-video")?.pause();
    openCommands(row,touchX);
  }
  function hold(start) {
    if (start !== press || start.moved || start.held) return;
    start.held = true;
    clearTap();
    handled = start;
    showMenu(start.row,start.x);
  }
  function tap(info, event) {
    const {row,media,menu} = info;
    const prior = first;
    clearTap();
    if (!row.isConnected || row.dataset.swiped || selectBar) return;
    const x = event.clientX, y = event.clientY, at = performance.now();
    if (prior?.row === row && prior.media === media && at-prior.at < 540 &&
        Math.hypot(x-prior.x,y-prior.y) < 48) {
      react(row,"❤️",true).catch(() => showToast(T.requestError,"error"));
      return;
    }
    if (menu?.classList.contains("media-reactions")) return showMenu(row,x);
    first = {row,media,x,y,at,timer:setTimeout(() => {
      first = null;
      if (!row.isConnected || selectBar || document.hidden || document.querySelector("dialog[open]")) return;
      // Programmatic activation takes the same immediate path as the keyboard.
      if (media) {
        if (media.isConnected) media.click();
      } else showMenu(row,x);
    },340)};
  }
  window.addEventListener("pagehide",reset);
  window.addEventListener("blur",reset);
  document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); });
  document.addEventListener("pointerdown", event => {
    handled = null;
    const info = surface(event.target);
    if (press || selectBar || !event.isPrimary || event.button || !info) return reset();
    if (first?.row === info.row && first.media === info.media) {
      clearTimeout(first.timer);
      first.timer = setTimeout(clearTap,420);
    } else clearTap();
    const start = press = {...info,id:event.pointerId,x:event.clientX,y:event.clientY,at:performance.now()};
    // Mobile browsers may target a nearby game button even when the finger
    // landed in the gutter. Treat it as cancelled, including the later click
    // whose coordinates may have been adjusted to the button by the browser.
    if (info.game && event.pointerType === "touch" &&
        document.elementFromPoint(start.x,start.y)?.closest(".bubble") !== info.game.closest(".bubble")) {
      start.moved = true;
      return clearTap();
    }
    start.timer = setTimeout(() => hold(start),430);
  },true);
  document.addEventListener("pointermove", event => {
    if (!press || press.id !== event.pointerId || press.held ||
        Math.hypot(event.clientX-press.x,event.clientY-press.y) < 14) return;
    press.moved = true;
    clearTimeout(press.timer);
    clearTap();
  },true);
  document.addEventListener("pointercancel", reset,true);
  document.addEventListener("pointerup", event => {
    const start = press;
    if (!start || event.pointerId !== start.id) return;
    clearTimeout(start.timer);
    const cancelled = start.moved || Math.hypot(event.clientX-start.x,event.clientY-start.y) > 16;
    if (!cancelled && performance.now()-start.at >= 430) hold(start);
    press = null;
    start.at = performance.now();
    if (cancelled || start.held) {
      handled = start;
      if (!start.held && !selectBar && start.media?.matches(".note-playback") &&
          event.clientX-start.x>=68 && Math.abs(event.clientY-start.y)<35 &&
          start.row.isConnected && !document.hidden) {
        start.row.dispatchEvent(new CustomEvent("circle-reply",{bubbles:true}));
      }
      return clearTap();
    }
    if (start.game || event.pointerType === "mouse") return;
    handled = start;
    tap(start,event);
  },true);
  document.addEventListener("keydown", () => { handled = null; clearTap(); },true);
  // A long press may put a reaction button directly under the finger.
  // Consume the compatibility click, including iOS MouseEvents with no detail.
  document.addEventListener("click", event => {
    if (!handled || !event.isTrusted || performance.now()-handled.at > 800) return;
    if (!handled.held && !handled.row.contains(event.target)) return;
    handled = null;
    event.preventDefault();
    event.stopImmediatePropagation();
  },true);
  box.addEventListener("click", event => {
    if (event.target.closest("dialog") || event.defaultPrevented) return;
    if (selectBar) {
      const row = event.target.closest(".bubble-row");
      if (row) {
        event.preventDefault();
        event.stopImmediatePropagation();
        toggleSelect(row);
      }
      return;
    }
    const info = surface(event.target);
    if (!info || info.game) return;
    const pointer = event.detail > 0 || event.pointerType || event.clientX || event.clientY;
    if (info.media && !pointer) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!pointer || info.menu) showMenu(info.row,event.clientX);
    else tap(info,event);
  },true);
  box.addEventListener("contextmenu", event => {
    const info = surface(event.target);
    if (!info || selectBar) return;
    event.preventDefault();
    if (press) hold(press);
    else { clearTap(); showMenu(info.row,event.clientX); }
  });
  box.addEventListener("dragstart", event => { if (surface(event.target)) event.preventDefault(); });
  box.addEventListener("selectstart", event => {
    if (event.target.closest?.(".bubble") && !event.target.closest("dialog,input,textarea")) event.preventDefault();
  });
})();

// Shared listening stays inside the existing authenticated conversation.
// A remote start only offers an invitation. Playback requires a local gesture.
(() => {
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const menu = document.querySelector(".message-form .attach-menu");
  const voice = document.querySelector(".voice-form");
  if (!box || !menu || !voice) return;
  const query = new URLSearchParams(location.search);
  if (box.dataset.around || query.get("q") || query.get("before") || query.get("saved") === "1") return;
  const path = menu.closest("form").getAttribute("action");
  const t = (ua,en) => document.documentElement.lang === "uk" ? ua : en;
  const together = t("Слухати разом","Listen together");
  const join = t("Долучитися","Join");
  const pause = t("Пауза для обох","Pause for both");
  const resume = t("Продовжити для обох","Resume for both");
  const stop = t("Завершити для обох","End for both");
  const clock = ms => {
    const sec = Math.floor(ms/1000);
    return Math.floor(sec/60)+":"+String(sec%60).padStart(2,"0");
  };
  function node(tag,cls,label) {
    const el = document.createElement(tag);
    el.className = cls;
    if (tag === "button") el.type = "button";
    if (label) el.textContent = label;
    return el;
  }
  const note = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.9" aria-hidden="true"><path d="M9 17V6l12-3v12M9 10l12-3"/><ellipse cx="6" cy="17.5" rx="3" ry="2.5"/><ellipse cx="18" cy="15.5" rx="3" ry="2.5"/></svg>';
  const option = node("button","attach-option song-option");
  const mark = node("span","attach-ic");
  mark.innerHTML = note;
  option.append(mark,together);
  const file = node("input","song-file");
  file.type = "file";
  file.accept = ".mp3,.m4a,.wav,audio/mpeg,audio/mp4,audio/wav";
  file.hidden = true;
  menu.querySelector(".attach-options").append(option,file);
  option.onclick = () => {
    menu.open = false;
    if(document.querySelector("dialog.music-share[open],dialog.song-upload[open]"))return;
    document.activeElement?.blur();
    const dialog = node("dialog","music-share music-invite");
    dialog.setAttribute("aria-label",together);
    const head = node("div","music-share-head");
    const cancel = node("button","music-cancel","×");
    cancel.autofocus=true;
    // Retain the initial hit target while WebKit dismisses the keyboard.
    cancel.addEventListener("pointerdown",event=>{
      if(!event.isPrimary||event.button!==0)return;
      event.preventDefault();
      try{cancel.setPointerCapture(event.pointerId);}catch{}
    });

    cancel.setAttribute("aria-label",T.close);
    head.append(node("strong","",together),cancel);
    const choices = node("div","music-choices");
    const jam = node("button","music-choice","Spotify Jam");
    const apple = node("button","music-choice","Apple Music");
    choices.append(jam,apple);
    const help = node("p","music-help");
    const source = node("div","music-source");
    const field = node("input","music-url");
    field.type = "url";
    field.autocomplete = "off";
    const maxLength = menu.closest("form").elements.body.maxLength;
    field.spellcheck = false;
    field.setAttribute("aria-label",t("Посилання","Link"));
    const notice = node("small","music-notice");
    notice.setAttribute("role","status");
    const send = node("button","btn btn-primary music-send");
    const local = node("button","music-local",t("Файл з пристрою","File from device"));
    local.insertAdjacentHTML("afterbegin",note);
    let service, channel, request, receipt, busy = false;
    function validate() {
      const parsed = chatMusicLink(field.value);
      const valid = parsed?.provider === service && parsed.href.length <= maxLength;
      send.disabled = !valid || busy;
      notice.textContent = !field.value.trim() ? "" : !valid ?
        t("Перевір посилання або вибраний сервіс.","Check the link or selected service.") :
        parsed.short ? t("Переконайся, що це запрошення Jam.","Check that this is a Jam invitation.") : "";
      return valid ? parsed.href : null;
    }
    function select(value) {
      if (busy || value === service) return;
      channel?.close();
      service = value;
      const isApple = value === "apple";
      jam.setAttribute("aria-pressed",String(!isApple));
      apple.setAttribute("aria-pressed",String(isApple));
      field.value = "";
      field.placeholder = isApple ? "https://music.apple.com/…" : "https://open.spotify.com/socialsession/…";
      send.textContent = isApple ? t("Надіслати музику","Share music") : t("Надіслати запрошення","Send invite");
      help.textContent = isApple ?
        t("Надішли трек, альбом або плейлист. На картці можна почати відлік удвох або вибрати SharePlay.",
          "Send a song, album or playlist. Use a shared countdown or choose SharePlay on the card.") :
        t("У Spotify запусти Jam і скопіюй посилання в меню «Запросити». На відстані обом потрібен Premium.",
          "In Spotify choose Jam → Invite → Copy link. Remote listening requires Premium for both.");
      source.replaceChildren();
      if (isApple && menu.dataset.musickit === "1" && window.BroadcastChannel) {
        const key = Array.from(crypto.getRandomValues(new Uint8Array(16)),b => b.toString(16).padStart(2,"0")).join("");
        channel = new BroadcastChannel("apple-song-"+key);
        channel.onmessage = e => {
          if (busy || !dialog.open || service !== "apple" || typeof e.data !== "string" ||
              chatMusicLink(e.data)?.provider !== "apple") return;
          field.value = e.data;
          validate();
          channel.postMessage("selected");
        };
        source.append(chatMusicExternal("/music/apple#"+key,t("Пошук в Apple Music ↗","Search Apple Music ↗"),"music-find"));
      } else {
        source.append(chatMusicExternal(isApple ? "https://music.apple.com/" : "https://open.spotify.com/",
          isApple ? t("В Apple Music ↗","Open Apple Music ↗") : t("Відкрити Spotify ↗","Open Spotify ↗"),"music-find"));
      }
      validate();
    }
    jam.onclick = () => select("spotify");
    apple.onclick = () => select("apple");
    field.oninput = validate;
    const paste = node("button","music-paste",t("Вставити","Paste"));
    function pasteLink(value) {
      const urls = value.match(/https?:\/\/\S+/gi);
      const link = urls?.length === 1 && chatMusicLink(urls[0]);
      if (!link || busy) return false;
      select(link.provider);
      field.value = urls[0];
      validate();
      return true;
    }
    field.onpaste = e => {
      if (pasteLink(e.clipboardData?.getData("text/plain") || "")) e.preventDefault();
    };
    paste.onclick = async () => {
      if(busy||paste.disabled)return;
      const provider=service, initial=field.value;
      const current=()=>dialog.open&&!busy&&service===provider&&field.value===initial;
      paste.disabled=true;
      try {
        const value=await navigator.clipboard.readText();
        if(!current()||pasteLink(value))return;
      } catch {} finally {paste.disabled=false;}
      if(!current())return;
      field.focus();
      notice.textContent = t("Встав посилання в поле.","Paste the link into the field.");
    };
    cancel.onclick = () => dialog.close();
    local.onclick = () => { dialog.close(); file.value = ""; file.click(); };
    dialog.onclose = () => { channel?.close(); request?.abort(); dialog.remove(); };
    send.onclick = async () => {
      const body = validate();
      if (!body || busy) return;
      if (body !== receipt?.body) receipt = {body,client_message_id:newMessageId()};
      busy = send.disabled = field.disabled = local.disabled = jam.disabled = apple.disabled = true;
      notice.textContent = t("Надсилаємо…","Sending…");
      request = new AbortController();
      const timeout = setTimeout(() => request.abort(),20000);
      try {
        const result = await postJson(path,receipt,request.signal);
        if (!result.ok || !Number.isSafeInteger(result.id)) throw new Error();
        dialog.close();
        box.dispatchEvent(new CustomEvent("chatattachment",{detail:result.id}));
      } catch (err) {
        notice.textContent = err.rejected ? err.message : T.chatUnconfirmed;
      } finally {
        clearTimeout(timeout);
        busy = send.disabled = field.disabled = local.disabled = jam.disabled = apple.disabled = false;
      }
    };
    select("spotify");
    const links = node("div","music-shortcuts");
    links.append(source);
    if (navigator.clipboard?.readText) links.append(paste);
    const content=node("div","music-invite-content");
    content.append(choices,help,links,field,notice,send,local);
    dialog.append(head,content);
    document.body.append(dialog);
    // Only the body scrolls. Keyboard changes must not recenter the close target.
    const viewport=window.visualViewport;
    function fitInvite(){
      if(!dialog.open||viewport?.scale>1)return;
      const height=Math.floor(viewport?.height||innerHeight);
      dialog.style.setProperty("--invite-height",height+"px");
      dialog.style.setProperty("--invite-offset",(viewport?.offsetTop||0)+"px");
    }
    dialog.addEventListener("close",()=>{
      viewport?.removeEventListener("resize",fitInvite);
      viewport?.removeEventListener("scroll",fitInvite);
    },{once:true});
    dialog.showModal();
    fitInvite();
    viewport?.addEventListener("resize",fitInvite);
    viewport?.addEventListener("scroll",fitInvite);
  };

  file.onchange = () => {
    menu.open = false;
    const track = file.files[0];
    if (!track) return;
    const limit = t("MP3, M4A (AAC) або WAV · до 10 МБ і 10 хв","MP3, M4A (AAC) or WAV · up to 10 MB and 10 min");
    if (!track.size || track.size > 10*1024*1024) return showToast(limit,"error");
    if(document.querySelector("dialog.song-upload[open]"))return;
    const dialog = node("dialog","song-upload");
    dialog.setAttribute("aria-label",together);
    const title = node("strong","",track.name.replace(/\.[^.]+$/,"") || t("Музика","Music"));
    const hint = node("p","muted",t("Трек залишиться в чаті. Натисни «Слухати разом» на треку, щоб запросити співрозмовника.",
      "The track stays in this chat. Tap Listen together on the track to invite your partner."));
    const notice = node("p","muted",limit);
    notice.setAttribute("role","status");
    const cancel = node("button","btn btn-secondary",T.cancel);
    const send = node("button","btn btn-primary",t("Надіслати","Send"));
    const id = newMessageId();
    let request;
    cancel.onclick = () => dialog.close();
    dialog.onclose = () => { request?.abort(); dialog.remove(); };
    send.onclick = async () => {
      if (send.disabled) return;
      send.disabled = true;
      notice.textContent = t("Надсилаємо трек…","Sending track…");
      const body = new FormData();
      body.set("voice",track);
      body.set("csrf_token",csrfToken());
      body.set("music_title",title.textContent.slice(0,96));
      body.set("client_message_id",id);
      request = new AbortController();
      const timeout = setTimeout(() => request.abort(),90000);
      try {
        const response = await fetch(voice.action,{method:"POST",body,headers:{Accept:"application/json"},
          redirect:"error",signal:request.signal});
        const result = await response.json();
        if (!response.ok || !result.ok || !Number.isSafeInteger(result.id)) {
          notice.textContent = result.error || T.requestError;
          return;
        }
        dialog.close();
        box.dispatchEvent(new CustomEvent("chatattachment",{detail:result.id}));
      } catch {
        notice.textContent = T.chatUnconfirmed;
      } finally {
        clearTimeout(timeout);
        send.disabled = false;
      }
    };
    dialog.append(title,hint,notice,cancel,send);
    document.body.append(dialog);
    dialog.showModal();
  };

  const bar = node("section","listen-bar");
  bar.setAttribute("aria-label",together);
  bar.hidden = true;
  const info = node("div","listen-info");
  const title = node("strong","listen-title");
  const sub = node("small","listen-status");
  const seek = node("input","listen-seek");
  seek.type = "range";
  seek.min = "0";
  seek.step = "100";
  seek.setAttribute("aria-label",t("Позиція для обох","Seek for both"));
  const toggle = node("button","listen-toggle");
  const close = node("button","listen-close","×");
  const disc = node("span","listen-disc");
  disc.innerHTML = note;
  const player = node("audio","listen-audio");
  player.preload = "none";
  info.append(title,sub,seek);
  bar.append(disc,info,toggle,close,player);
  title.setAttribute("aria-live","polite");
  document.querySelector(".conversation-head").append(bar);
  let state, joined = false, missed, busy = false, dragging = false;
  let sampleTime = 0, ignoreBefore = 0, pendingPlay, expiry;
  function position() {
    return Math.min(state.duration,state.position + (state.playing ? performance.now()-sampleTime : 0));
  }
  function paintTime() {
    if (!state || !joined) return;
    if (!dragging) seek.value = position();
    const label = clock(+seek.value)+" / "+clock(state.duration);
    seek.setAttribute("aria-valuetext",label);
    sub.textContent = label;
  }
  function render() {
    bar.hidden = !state || state.session === missed;
    if (bar.hidden) return;
    title.textContent = state.title;
    seek.hidden = !joined;
    seek.max = state.duration - 1;
    bar.classList.toggle("listening",joined);
    bar.classList.toggle("spinning",joined && state.playing && !player.paused);
    const action = joined ? (state.playing ? pause : resume) : join;
    toggle.setAttribute("aria-label",action);
    toggle.title = action;
    if (joined && toggle.dataset.icon !== action) {
      toggle.dataset.icon = action;
      toggle.innerHTML = state.playing ?
        '<svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor" aria-hidden="true"><rect x="3" y="2" width="4" height="14" rx="1.5"/><rect x="11" y="2" width="4" height="14" rx="1.5"/></svg>' :
        '<svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor" aria-hidden="true"><path d="M4 1L17 9 4 17Z"/></svg>';
    } else if (!joined) {
      delete toggle.dataset.icon;
      toggle.textContent = join;
      sub.textContent = together;
    }
    close.title = joined ? stop : T.close;
    close.setAttribute("aria-label",close.title);
    paintTime();
  }
  function detach() {
    joined = dragging = false;
    pendingPlay = null;
    player.pause();
    player.removeAttribute("src");
    player.load();
  }
  function align() {
    if (!joined || !state || !player.readyState || dragging || player.seeking ||
        !player.src.endsWith("/voice/"+state.id)) return;
    const target = position()/1000;
    if (Math.abs(player.currentTime-target) > .35 && target < player.duration) player.currentTime = target;
  }
  function play() {
    if (pendingPlay || !player.paused || player.ended) return;
    const attempt = pendingPlay = player.play();
    attempt.catch(err => {
      if (attempt !== pendingPlay || err.name === "AbortError") return;
      detach();
      render();
      showToast(t("Торкнися «Долучитися», щоб увімкнути звук.","Tap Join to enable audio."));
    }).finally(() => { if (attempt === pendingPlay) pendingPlay = null; });
  }
  document.addEventListener("orysa:apple-player", () => {
    if (joined) { detach(); render(); }
  });
  function connect(id,playing) {
    document.querySelector('.music-apple .music-open[aria-expanded="true"]')?.click();
    detach();
    joined = true;
    player.src = "/voice/"+id;
    if (playing) play();
    else player.load();
  }
  function apply(next,start,localStart=false) {
    const now = performance.now();
    const changed = state?.version !== next?.version;
    if (!localStart && state?.session !== next?.session && joined) detach();
    state = next;
    sampleTime = now - Math.min(500,(now-start)/2);
    clearTimeout(expiry);
    if (state) {
      // Bound playback after network loss and expire finished invitations.
      const remaining = state.playing ? state.duration - position() : 12000;
      expiry = setTimeout(leave,Math.min(remaining,12000));
    }
    if (state && joined) {
      if (!state.playing) player.pause();
      align();
      if (state.playing && changed) play();
    }
    if (changed || localStart) render();
    else paintTime();
  }
  async function control(action,values={}) {
    if (busy || !navigator.onLine) return;
    busy = true;
    const begin = performance.now();
    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(),8000);
    if (action === "start") {
      clearTimeout(expiry);
      missed = null;
      connect(values.id,true);
    } else if (action === "play") play();
    else if (action === "pause") player.pause();
    try {
      const response = await postJson(path+"/listen",{action,version:state?.version,...values},request.signal);
      if (begin >= ignoreBefore) apply(response.listening,begin,action === "start");
    } catch (err) {
      if (action === "start") leave();
      else if (action === "play") detach();
      else if (action === "pause" && state?.playing && joined) play();
      render();
      showToast(err.rejected ? err.message : T.requestError,"error");
    } finally {
      clearTimeout(timeout);
      ignoreBefore = performance.now();
      busy = false;
      box.dispatchEvent(new Event("chatrefresh"));
    }
  }
  toggle.onclick = () => {
    if (!state || busy) return;
    if (joined) return control(state.playing ? "pause" : "play");
    connect(state.id,state.playing);
    render();
    box.dispatchEvent(new Event("chatrefresh"));
  };
  close.onclick = () => {
    if (!state || busy) return;
    if (joined) return control("stop");
    missed = state.session;
    render();
  };
  seek.oninput = () => { dragging = true; paintTime(); };
  seek.onpointercancel = () => { dragging = false; };
  seek.onchange = () => {
    dragging = false;
    control("seek",{position:+seek.value});
  };
  player.onpause = () => {
    // Respect a local interruption (phone call or system pause).
    if (joined && !busy && state?.playing && player.paused && !player.ended) {
      detach();
      render();
    }
  };
  player.onerror = () => {
    if (!player.error || !joined) return;
    detach();
    render();
    showToast(t("Не вдалося відтворити трек.","Unable to play the track."),"error");
  };
  player.onloadedmetadata = align;
  player.onplaying = () => { align(); render(); };
  player.ontimeupdate = paintTime;
  function leave() {
    clearTimeout(expiry);
    ignoreBefore = performance.now();
    if (joined) detach();
    state = null;
    render();
  }
  window.addEventListener("offline",leave);
  window.addEventListener("pagehide",leave);
  // Stop if access was revoked or polling stalled. Never let old audio run indefinitely.
  box.addEventListener("chatdenied",leave);


  function tracks() {
    for (const audio of box.querySelectorAll("audio[data-music][controls]")) {
      const id = Number(audio.closest(".bubble-row").id.slice(4));
      const button = node("button","song-track");
      const name = node("strong","",audio.dataset.music);
      const hint = node("small","",together+" · "+clock(audio.dataset.seconds*1000));
      const badge = node("span","listen-disc");
      badge.innerHTML = note;
      button.append(badge,name,hint);
      button.onclick = () => {
        if (busy) return;
        if (state?.id === id) {
          missed = null;
          if (!joined) toggle.click();
          else render();
        } else control("start",{id});
      };
      audio.controls = false;
      audio.parentElement.replaceChildren(audio,button);
    }
  }
  tracks();
  box.addEventListener("chatupdate",({detail}) => {
    if (detail.messages?.length) tracks();
    if (!busy && detail.pollStart >= ignoreBefore) apply(detail.listening,detail.pollStart);
  });
})();

// Store just the selected inbox category and scroll offset on this history
// entry. No draft, message or search text goes into history or the URL.
(() => {
  const inbox = document.querySelector("main.chat-inbox");
  const viewer = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  if (!inbox || !viewer) return;
  inbox.addEventListener("click", event => {
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (!event.target.closest("a.dialog, a.saved-shortcut, a.sealed-link")) return;
    const category = inbox.querySelector('.inbox-filters [aria-pressed=true]')?.dataset.filter;
    if (!category) return;
    try {
      history.replaceState({...history.state, orysaInbox:{viewer,category,y:scrollY}}, "");
    } catch {}
  });
  window.addEventListener("pageshow", event => {
    if (event.persisted) return;
    const last = history.state?.orysaInbox;
    if (!last || last.viewer !== viewer) return;
    const choice = [...inbox.querySelectorAll(".inbox-filters [data-filter]")].find(b => b.dataset.filter === last.category);
    if (!choice) return;
    choice.click();
    if (Number.isFinite(last.y) && !location.hash) requestAnimationFrame(() => window.scrollTo({top:last.y,behavior:"instant"}));
  });
})();

// Jumping to a quoted message used to lose the reading position. Keep a
// short, in-memory trail of the replies themselves, separate from drafts.
(() => {
  const historyBox = document.querySelector(".conversation");
  const composer = document.querySelector("main > .message-form");
  if (!historyBox || !composer) return;
  const uk = document.documentElement.lang === "uk";
  const trail = [];
  const back = document.createElement("button");
  back.type = "button";
  back.hidden = true;
  back.className = "quote-return";
  back.textContent = uk ? "↶ До відповіді" : "↶ Back to reply";
  composer.append(back);
  let highlighted, timer;
  function highlight(row) {
    clearTimeout(timer);
    highlighted?.classList.remove("quote-highlight");
    highlighted = row;
    row.classList.add("quote-highlight");
    timer = setTimeout(() => row.classList.remove("quote-highlight"), 1900);
  }
  historyBox.addEventListener("click", event => {
    if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const quote = event.target.closest(".bubble-quote a");
    const row = quote?.closest(".bubble-row");
    const target = quote?.hash && document.getElementById(quote.hash.slice(1));
    if (!row || !target || !historyBox.contains(target) || !target.matches(".bubble-row")) return;
    if (trail.at(-1)?.id !== row.id) {
      trail.push({id:row.id,offset:row.getBoundingClientRect().top});
      if (trail.length > 8) trail.shift();
    }
    highlight(target);
    back.hidden = false;
    historyBox.classList.add("has-quote-return");
    // For a nearby voice quote both rows may already be visible. Keep
    // the return action clear of the last reply without moving a distant target.
    if (target.querySelector(".voice-note") && row.querySelector(".voice-cue")) {
      requestAnimationFrame(() => {
        if (back.hidden || !row.isConnected || !target.isConnected) return;
        const bottom = row.getBoundingClientRect().bottom;
        const overlap = bottom + 8 - back.getBoundingClientRect().top;
        const head = document.querySelector(".conversation-head")?.getBoundingClientRect().bottom || 0;
        if (overlap > 0 && bottom <= composer.getBoundingClientRect().top &&
            target.getBoundingClientRect().top >= head + overlap) {
          window.scrollBy({top:overlap, behavior:"instant"});
        }
      });
    }
  }, true);
  back.onclick = () => {
    let item;
    let row;
    while (trail.length) {
      item = trail.pop();
      row = document.getElementById(item.id);
      if (row && historyBox.contains(row)) break;
      item = null;
    }
    back.hidden = !trail.length;
    historyBox.classList.toggle("has-quote-return", !back.hidden);
    if (!item) return;
    const head = document.querySelector(".conversation-head")?.getBoundingClientRect().bottom || 0;
    const bottom = Math.min(innerHeight, composer.getBoundingClientRect().top);
    const top = Math.max(head + 8, Math.min(item.offset, bottom - Math.min(110, row.offsetHeight) - 14));
    row.tabIndex = -1;
    row.focus({preventScroll:true});
    window.scrollBy({top:row.getBoundingClientRect().top-top,behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"instant":"smooth"});
    highlight(row);
  };
  function clear() {
    trail.length = 0;
    back.hidden = true;
    historyBox.classList.remove("has-quote-return");
    highlighted?.classList.remove("quote-highlight");
  }
  composer.addEventListener("click", e => {if (e.target.closest(".chat-jump")) clear();});
  composer.addEventListener("submit", clear);
  historyBox.addEventListener("messagechange", () => {
    if (!trail.some(item => historyBox.contains(document.getElementById(item.id)))) clear();
  });
})();

// A voice reply is ordinary editable text, so older clients can read it.
// Only an accessible voice note in this conversation can make a time seekable.
(() => {
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const input = document.querySelector(".direct-chat .message-form #reply-box");
  if (!box || !input) return;
  const uk = document.documentElement.lang === "uk";
  let denied = false;
  const media = "audio.note-media[src]:not([data-music])";
  function valid(audio, seconds) {
    if (denied || !audio || !box.contains(audio) || !audio.matches(media)) return false;
    const total = Number.isFinite(audio.duration) ? audio.duration : Number(audio.dataset.seconds);
    return seconds > 0 && seconds < total && audio.parentElement.querySelector(".note-play:enabled");
  }

  function addAction(host) {
    const audio = host.querySelector(media);
    const slider = host.querySelector(".note-track input");
    if (!audio || !slider || host.querySelector(".note-reply")) return;
    const action = document.createElement("button");
    action.type = "button";
    action.className = "note-reply";
    action.textContent = "↶";
    host.append(action);
    function sync() {
      const seconds = Number(host.dataset.elapsed);
      action.hidden = slider.disabled || !valid(audio, seconds);
      if (action.hidden) return;
      const stamp = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
      const label = (uk ? "Відповісти з позначкою " : "Reply at ") + stamp;
      if (action.title !== label) {
        action.title = label;
        action.setAttribute("aria-label", label);
      }
      return seconds;
    }
    new MutationObserver(sync).observe(host, {attributes:true, attributeFilter:["data-elapsed"]});
    sync();
    action.onclick = () => {
      const seconds = sync();
      if (!seconds || input.disabled || input.readOnly || box.classList.contains("msg-selecting")) return;
      const id = Number(host.closest(".bubble-row").id.slice(4));
      audio.pause();
      box.dispatchEvent(new CustomEvent("voicereply", {detail:{id, seconds}}));
    };
  }

  function addCue(body) {
    const match = /^\[(\d+):([0-5]\d)\](?=\s|$)/.exec(body.dataset.rawBody);
    if (!match) return;
    const seconds = Number(match[1]) * 60 + Number(match[2]);
    const quote = body.closest(".bubble").querySelector(".bubble-quote[data-reply-to]");
    const link = quote?.querySelector("a");
    const original = link && document.getElementById("msg-" + quote.dataset.replyTo);
    const audio = original?.querySelector(media);
    const current = body.querySelector(".voice-cue");
    if (!valid(audio, seconds)) {
      if (current) current.replaceWith(current.textContent);
      return;
    }
    if (current || !body.firstChild?.nodeValue?.startsWith(match[0])) return;
    const cue = document.createElement("button");
    cue.type = "button";
    cue.className = "voice-cue";
    cue.textContent = match[0];
    cue.setAttribute("aria-label", (uk ? "Перейти до " : "Jump to ") + match[0].slice(1,-1));
    cue.onclick = () => {
      if (!valid(audio, seconds) || box.classList.contains("msg-selecting")) return;
      // Reuse the normal quote jump and its Back to reply trail.
      quote.querySelector("a")?.click();
      audio.dispatchEvent(new CustomEvent("voicecue", {detail:seconds}));
    };
    body.firstChild.splitText(match[0].length);
    body.firstChild.replaceWith(cue);
  }
  function enhance() {
    if (!denied && box.dataset.reader !== "1") box.querySelectorAll(".voice-note").forEach(addAction);
    box.querySelectorAll('.bubble > p[data-raw-body^="["]').forEach(addCue);
  }
  box.addEventListener("chatdenied", () => {
    denied = true;
    box.querySelectorAll(".note-reply").forEach(action => action.remove());
    enhance();
  });
  // Older imports may only learn the duration on an explicit Play.
  box.addEventListener("durationchange", event => {
    if (event.target.matches(media)) enhance();
  }, true);
  for (const type of ["chatack", "chatupdate", "messagechange"]) box.addEventListener(type, enhance);
  enhance();
})();
