// Keep Orysa's existing observer, captions, trim limits and keyboard navigation.
// In full-frame mode the same player exposes its complete native controls.
(() => {
  const feed = document.querySelector(".watch-page .watch-feed");
  if (!feed || feed.hasAttribute("data-watch-controls")) return;
  feed.setAttribute("data-watch-controls","");
  const uk = document.documentElement.lang === "uk";
  const tab = document.querySelector('.bottom-nav a[href="/"]');
  if (tab) tab.setAttribute("aria-current", "location");

  // Keep a single speculative player. Only the existing autoplay observer
  // can start a clip. Priming must never count as a play or completion.
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const connection = navigator.connection;
  let direction = 1, lastTop = feed.scrollTop, lastAt = performance.now();
  let warm, raf, settle, away = false;
  const at = i => feed.children[i]?.querySelector("video[data-autoplay-video]");
  const constrained = () => connection?.saveData || /2g|3g/.test(connection?.effectiveType || "") ||
    (connection?.downlink > 0 && connection.downlink < 1.5) || navigator.onLine === false;
  function release() {
    if (!warm) return;
    const v = warm;
    warm = null;
    v.preload = "none";
    if (v.paused && !v.played.length && !v.dataset.userPaused && v.networkState === 2) v.load();
  }
  function plan(settled = false) {
    if (away || document.hidden || !feed.isConnected) return release();
    const h = feed.clientHeight;
    if (!h) return;
    const top = Math.max(0, feed.scrollTop);
    const now = performance.now();
    const delta = top - lastTop;
    const fast = Math.abs(delta) / Math.max(1, now - lastAt) > h / 240;
    if (Math.abs(delta) > 2) direction = Math.sign(delta);
    lastTop = top;
    lastAt = now;
    // Follow the gesture until the destination snaps, including a reversal.
    const position = top / h;
    const index = Math.round(position);
    const current = at(index);
    const origin = direction > 0 ? Math.floor(position + .002) : Math.ceil(position - .002);
    const next = at(origin + direction);
    const stillOnly = constrained() || motion.matches;
    if (current) window.orysaHoldPoster?.(current);
    if (warm && current === warm) {
      warm.preload = "none";
      warm = null;
    }
    if (warm && (stillOnly || warm !== next || !warm.isConnected)) release();
    if (!current || !next || next === current) return;
    // A fast flick only needs a still until we know where it landed.
    const moving = Math.abs(position - index) > .002;
    // Give a cold start the entire connection. A gesture can promote the
    // next still immediately, even if the opening clip is stalled.
    if (moving || (!stillOnly && !current.paused && current.readyState >= 2)) {
      window.orysaHoldPoster?.(next);
    }
    if (stillOnly || fast || warm || current.paused || current.readyState < 3 ||
        next.played.length || !next.paused || next.error || next.readyState >= 2 ||
        next.dataset.userPaused || next.dataset.hls || !next.src.startsWith(location.origin + "/")) return;
    const studio = next.closest("[data-studio-film]");
    if (!studio && !next.src.startsWith(location.origin + "/media/")) return;
    // On networks with no cost signal, wait for actual swipe intent.
    if (!moving && (!settled || !connection?.effectiveType || navigator.deviceMemory < 2)) return;
    warm = next;
    next.preload = studio ? "auto" : "metadata";
  }
  function schedule() {
    if (!raf) raf = requestAnimationFrame(() => { raf = 0; plan(); });
    clearTimeout(settle);
    settle = setTimeout(() => plan(true), 550);
  }
  function suspend() {
    cancelAnimationFrame(raf);
    raf = 0;
    clearTimeout(settle);
    release();
  }
  feed.addEventListener("scroll", schedule, {passive:true});
  feed.addEventListener("playing", schedule, true);
  connection?.addEventListener?.("change", schedule);
  motion.addEventListener?.("change", schedule);
  window.addEventListener("offline", suspend);
  window.addEventListener("online", schedule);
  window.addEventListener("pagehide", () => { away = true; suspend(); });
  window.addEventListener("pageshow", () => { away = false; schedule(); });
  document.addEventListener("visibilitychange", () => document.hidden ? suspend() : schedule());

  async function share(link) {
    const url = link.href;
    if (navigator.share) {
      try {
        await navigator.share({url});
        return;
      } catch (error) {
        if (error.name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      showToast(uk ? "Посилання скопійовано" : "Link copied");
    } catch {
      // The OS may not allow either API in an embedded browser.
      window.prompt(uk ? "Скопіюйте посилання" : "Copy link", url);
    }
  }
  feed.addEventListener("click", event => {
    const link = event.target.closest("a.watch-share");
    if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    share(link);
  });

  // Batch all layout reads for this page before updating the caption buttons.
  // Reading clientHeight after inserting every button forced a layout per slide.
  const captions = window.ResizeObserver && new ResizeObserver(entries => {
    const changes = [];
    for (const {target} of entries) {
      if (target.classList.contains("is-expanded")) continue;
      const button = target.nextElementSibling;
      if (button?.matches(".watch-more-caption"))
        changes.push([button, target.scrollHeight <= target.clientHeight + 2]);
    }
    for (const [button, hidden] of changes) if (button.hidden !== hidden) button.hidden = hidden;
  });
  // A swipe cancels a pending single tap, including one that would otherwise
  // fire after the user returned to the previous slide.
  let tap, active;
  const cancelTap = () => clearTimeout(tap);
  function stop() {
    cancelTap();
    if (active && !active.paused && active !== document.pictureInPictureElement) {
      active.dataset.autoPaused = "1";
      active.pause();
    }
  }
  feed.addEventListener("scroll", cancelTap, {passive:true});
  feed.addEventListener("play", ({target}) => {
    if (!target.matches("video[data-autoplay-video]") || target.paused) return;
    if (active !== target) stop();
    active = target;
    if (document.hidden) stop();
  }, true);
  feed.addEventListener("pause", ({target}) => {
    if (target === active && target.paused) active = null;
  }, true);
  function visibility() { if (document.hidden) stop(); }
  document.addEventListener("visibilitychange", visibility);
  window.addEventListener("pagehide", stop);
  const seen = new WeakSet();
  function connect(slide) {
    const video = slide.querySelector("video[data-autoplay-video]");
    const play = slide.querySelector(".watch-play");
    const sound = slide.querySelector(".watch-sound");
    if (!video || !play || !sound || !slide.querySelector(".watch-fit")) return;
    const caption = slide.querySelector(".slide-body");
    if (seen.has(video)) {
      if (caption?.textContent) captions?.observe(caption);
      return;
    }
    seen.add(video);
    // Reduced motion keeps the player paused. Decode a still only while in view.
    // bindVideoCover respects Save-Data and never seeks the actual player.
    if (!video.poster && !video.dataset.watchPoster && motion.matches) {
      bindVideoCover(video, Number(video.dataset.trimStart) || 0.001);
    }
    if (caption?.textContent) {
      const expand = document.createElement("button");
      expand.type = "button";
      expand.className = "watch-more-caption";
      expand.setAttribute("aria-expanded","false");
      expand.textContent = uk ? "Більше" : "More";
      expand.onclick = () => {
        const open = caption.classList.toggle("is-expanded");
        expand.textContent = open ? (uk ? "Згорнути" : "Less") : (uk ? "Більше" : "More");
        expand.setAttribute("aria-expanded", String(open));
        if (!open) caption.parentElement.scrollTop = 0;
      };
      caption.after(expand);
      if (captions) captions.observe(caption);
      else expand.hidden = caption.scrollHeight <= caption.clientHeight + 2;
    }
    // Let the browser manage touch, mouse and assistive input. Preview the
    // position during a drag, then make just one decoder seek on release.
    const seek = document.createElement("input");
    seek.type = "range";
    seek.className = "watch-seek";
    seek.setAttribute("aria-label", uk ? "Позиція відео" : "Video position");
    seek.step = "0.01";
    const start = Number(video.dataset.trimStart) || 0;
    const limit = Number(video.dataset.trimEnd) || Infinity;
    // Count the union of actual playback ranges inside the edit. A drag
    // to the last frame, loading a poster or looping a short segment is
    // not a completion. The server marks only eligible account/post pairs.
    if (slide.hasAttribute("data-learn-watch")) {
      const id = slide.querySelector("button[data-like]")?.dataset.like;
      function measurePlayback() {
        if (!id || document.hidden || video.error) return;
        const end = Math.min(limit, video.duration);
        if (!Number.isFinite(end) || end <= start) return;
        const played = video.played;
        let duration = 0;
        for (let i = 0; i < played.length; i++) {
          duration += Math.max(0, Math.min(end, played.end(i)) - Math.max(start, played.start(i)));
        }
        const fraction = duration / (end - start);
        if (fraction < 0.8) return;
        video.removeEventListener("timeupdate", measurePlayback);
        postJson("/posts/" + id + "/completion", {fraction:Math.min(1, fraction)}).catch(() => {});
      }
      video.addEventListener("timeupdate", measurePlayback);
    }
    const bar = slide.querySelector(".watch-progress");
    const time = document.createElement("span");
    time.className = "watch-time";
    time.setAttribute("aria-hidden","true");
    slide.append(seek, time);
    function clock(seconds) {
      return Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2,"0");
    }
    const tick = () => {
      const length = Math.min(limit, video.duration) - start;
      seek.hidden = !!video.error || !Number.isFinite(length) || length <= 0;
      if (seek.hidden) {
        time.textContent = "";
        return;
      }
      if (Number(seek.max) !== length) seek.max = String(length);
      if (!seek.matches("[data-preview]")) seek.valueAsNumber = Math.max(0,video.currentTime - start);
      const pos = seek.valueAsNumber;
      const label = clock(pos) + " / " + clock(Math.ceil(length));
      if (seek.getAttribute("aria-valuetext") !== label) seek.setAttribute("aria-valuetext", label);
      const value = seek.hasAttribute("data-preview") ? label : clock(Math.ceil(Math.max(0,length - pos)));
      if (time.textContent !== value) time.textContent = value;
    };
    function reset() {
      seek.removeAttribute("data-preview");
      bar?.style.removeProperty("--preview");
      tick();
    }
    function commit() {
      // Seeking to the exact out-point would immediately loop back to the start.
      const last = Math.max(0, Number(seek.max) - 0.05);
      if (!seek.hidden) video.currentTime = start + Math.min(last,seek.valueAsNumber);
      reset();
    }
    seek.addEventListener("input", () => {
      seek.setAttribute("data-preview","");
      bar?.style.setProperty("--preview",seek.valueAsNumber / Number(seek.max));
      tick();
    });
    seek.addEventListener("change",commit);
    seek.addEventListener("pointercancel",reset);
    seek.addEventListener("keydown",event => {
      const right = getComputedStyle(seek).direction === "rtl" ? -1 : 1;
      const step = {ArrowRight:right, ArrowLeft:-right, ArrowUp:1, ArrowDown:-1}[event.key];
      if (!step || event.altKey || event.metaKey || event.ctrlKey) return;
      event.preventDefault();
      seek.valueAsNumber += step * (event.shiftKey ? 5 : 1);
      commit();
    });
    for (const type of ["timeupdate","durationchange","seeking"]) video.addEventListener(type,tick);
    for (const type of ["error","emptied"]) video.addEventListener(type,reset);
    tick();
    const errorText = document.createElement("p");
    errorText.className = "watch-media-error";
    errorText.setAttribute("role", "status");
    let wait, deadline, waitingAt, resumeAt, timedOut = false, attempt = 0;
    function inView() {
      if (away || document.hidden || !feed.isConnected || !feed.contains(video)) return false;
      const rect = slide.getBoundingClientRect();
      return rect.top <= innerHeight / 2 && rect.bottom >= innerHeight / 2;
    }
    function stalled() {
      return !video.paused && !video.ended && !video.error &&
        video.readyState < HTMLMediaElement.HAVE_FUTURE_DATA;
    }
    function buffered() {
      clearTimeout(wait);
      clearTimeout(deadline);
      wait = deadline = undefined;
      slide.removeAttribute("data-buffering");
      if (timedOut) {
        timedOut = false;
        refresh();
      }
    }
    function waiting() {
      // Browsers may repeat waiting/stalled without making any progress.
      // Keep the first deadline. A timeout only offers a manual retry.
      if (deadline || timedOut || !stalled() || !inView()) return;
      waitingAt = video.currentTime;
      wait = setTimeout(() => {
        if (!stalled() || !inView()) return buffered();
        slide.setAttribute("data-buffering", "");
      }, 600);
      deadline = setTimeout(() => {
        if (!stalled() || !inView()) return buffered();
        slide.removeAttribute("data-buffering");
        timedOut = true;
        refresh();
      }, 10000);
    }
    for (const type of ["play","waiting","stalled"]) video.addEventListener(type,waiting);
    for (const type of ["playing","pause","error","emptied","ended"]) video.addEventListener(type,buffered);
    video.addEventListener("timeupdate", () => {
      if (deadline && !video.seeking && video.readyState >= 2 && video.currentTime !== waitingAt) buffered();
    });
    function refresh() {
      const full = slide.classList.contains("watch-framed");
      const failed = !!video.error || timedOut;
      video.controls = full;
      play.hidden = full && !failed;
      sound.hidden = full || failed || slide.hasAttribute("data-studio-film");
      if (failed) {
        errorText.textContent = timedOut ? (uk ? "Відео довго завантажується" : "Video is taking too long")
          : (uk ? "Відео не завантажилося" : "Video could not load");
        if (!errorText.isConnected) slide.append(errorText);
      } else errorText.remove();
      sound.setAttribute("aria-pressed", String(!video.muted));
      play.toggleAttribute("data-retry", failed);
      play.classList.toggle("is-playing", !failed && !video.paused);
      play.setAttribute("aria-label", failed ? (uk ? "Повторити" : "Retry") :
        video.paused ? (uk ? "Відтворити" : "Play") : (uk ? "Пауза" : "Pause"));
    }
    function resume() {
      if (resumeAt == null || video.paused || !inView() || video.readyState < 1) return;
      const end = Math.min(video.duration, limit);
      const position = resumeAt >= end ? start : Math.max(start, resumeAt);
      // Streaming WebM can report an infinite duration while fully seekable.
      // Never jump outside a moving live stream's available ranges.
      const ranges = video.seekable;
      if (Number.isFinite(end) && end > start) video.currentTime = position;
      else for (let i = 0; i < ranges.length; i++) {
        if (ranges.start(i) <= position && position < ranges.end(i)) {
          video.currentTime = position;
          break;
        }
      }
      resumeAt = undefined;
    }
    video.addEventListener("loadedmetadata", resume);
    video.addEventListener("play", resume);
    function toggle() {
      if (video.error || timedOut) {
        if (!inView()) return;
        cancelTap();
        // Keep the same source, mute state, captions and HLS fallback.
        resumeAt = video.currentTime || resumeAt;
        buffered();
        video.load();
        refresh();
      } else if (!video.paused) return video.pause();
      const id = ++attempt;
      video.play().catch(error => {
        if (id !== attempt || error.name === "AbortError") return;
        buffered();
        if (!video.error && inView()) {
          video.controls = true;
          showToast(uk ? "Не вдалося відтворити відео" : "Could not play video", "error");
        }
      });
    }
    play.addEventListener("click", toggle);
    sound.addEventListener("click", () => {
      video.muted = !video.muted;
      if (!video.muted && video.paused) toggle();
    });
    // Let long press (2×), swiping and double taps (seek/like) keep priority.
    let down, suppressClick = false;
    video.addEventListener("pointerdown", () => {
      clearTimeout(tap);
      suppressClick = false;
      down = performance.now();
    });
    slide.addEventListener("watchdoubletap", () => {
      clearTimeout(tap);
      suppressClick = true;
    });
    video.addEventListener("click", event => {
      clearTimeout(tap);
      if (suppressClick || video.controls || event.detail > 1 || performance.now() - down > 420) return;
      tap = setTimeout(() => {
        const box = slide.getBoundingClientRect();
        if (!document.hidden && !video.controls && box.top <= innerHeight / 2 && box.bottom >= innerHeight / 2) toggle();
      }, 410);
    });
    video.addEventListener("dblclick", () => clearTimeout(tap));
    for (const type of ["play", "pause", "volumechange", "error", "emptied", "loadeddata"]) video.addEventListener(type, refresh);
    new MutationObserver(refresh).observe(slide, {attributes: true, attributeFilter: ["class"]});
    refresh();
  }
  feed.querySelectorAll(".slide").forEach(connect);
  plan();
  const slides = new MutationObserver(records => {
    if (active && !feed.contains(active)) {stop(); active = null;}
    for (const {addedNodes,removedNodes} of records) {
      for (const node of removedNodes) {
        const caption = node.querySelector?.(".slide-body");
        if (caption) captions?.unobserve(caption);
      }
      for (const node of addedNodes) if (node.matches?.(".slide")) connect(node);
    }
    schedule();
  });
  slides.observe(feed, {childList:true});
  window.addEventListener("orysa:depart", () => {
    stop();
    slides.disconnect();
    captions?.disconnect();
    window.removeEventListener("pagehide",stop);
    document.removeEventListener("visibilitychange",visibility);
  }, {once:true});
})();

// The selected mood only travels with this Watch queue. No saved profile.
(() => {
  const tab = document.querySelector('.watch-page .watch-tabs a[aria-current="page"]');
  if (!tab || tab.hasAttribute("data-mood-ready")) return;
  const query = new URL(tab.href).searchParams;
  const mode = query.get("mode");
  if (mode !== "foryou" && mode !== "channels" || !window.HTMLDialogElement) return;
  tab.setAttribute("data-mood-ready","");
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const choices = [
    ["calm", t("Спокій", "Calm"), t("Природа й подорожі", "Nature & travel"), "M2 9q5-5 10 0t10 0M2 15q5-5 10 0t10 0"],
    ["energy", t("Драйв", "Energy"), t("Музика, танці й спорт", "Music, dance & sports"), "M14 2 4 14h7l-1 8 10-12h-7z"],
    ["curious", t("Цікавість", "Curiosity"), t("Наука й відкриття", "Science & discovery"), "M12 2a10 10 0 1 0 .01 0M16 8l-2.5 5.5L8 16l2.5-5.5z"],
    ["inspired", t("Натхнення", "Inspiration"), t("Стиль і культура", "Style & culture"), "M10 4q0 8 8 9-8 1-8 9-1-8-8-9 7-1 8-9ZM19 2v6m-3-3h6"],
    ["", t("Звичайна добірка", "Standard mix"), "", "M3 12h3q3 0 3-4V5m0 14v-3q0-4 3-4h2q3 0 3 4v3m0-14v3q0 4 3 4h1"]
  ];
  let active = choices.find(([key]) => key === query.get("mood")) || choices.at(-1);
  function element(tag, name, text) {
    const el = document.createElement(tag);
    el.className = "mood-" + name;
    if (text) el.textContent = text;
    if (tag === "button") el.type = "button";
    return el;
  }
  function symbol(path) {
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const line = document.createElementNS(icon.namespaceURI, "path");
    line.setAttribute("d", path);
    icon.append(line);
    icon.setAttribute("viewBox", "0 0 24 24");
    icon.setAttribute("aria-hidden", "true");
    return icon;
  }
  const open = element("button", "open");
  open.setAttribute("aria-haspopup", "dialog");
  function labelButton() {
    open.dataset.mood = active[0];
    open.replaceChildren(symbol(active[3]), active[0] ? active[1] : t("Настрій", "Mood"), symbol("M6 9l6 6 6-6"));
  }
  labelButton();
  const dialog = element("dialog", "picker");
  const title = element("h2", "title", t("Під настрій", "Pick a mood"));
  title.id = "mood-title";
  dialog.setAttribute("aria-labelledby", title.id);
  const close = element("button", "close", "×");
  close.setAttribute("aria-label", t("Закрити", "Close"));
  const hint = element("p", "hint", t("Покажемо схожі відео першими в цій добірці.", "Matching videos will play first in this mix."));
  const grid = element("div", "grid");
  dialog.append(title, close, hint, grid);
  for (const choice of choices) {
    const [key, label, description, path] = choice;
    const link = element("a", "choice");
    link.dataset.mood = key;
    if (choice === active) link.setAttribute("aria-current", "true");
    const url = new URL("/watch", location.origin);
    url.searchParams.set("mode", mode);
    if (key) url.searchParams.set("mood", key);
    if (mode === "foryou" && new URLSearchParams(location.search).has("studio")) url.searchParams.set("studio", "1");
    link.href = url.href;
    if (key) link.append(symbol(path));
    link.append(element("strong", "label", label));
    if (description) link.append(element("small", "note", description));
    link.onclick = event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      dialog.close();
      if (choice === active) return event.preventDefault();
      if (mode !== "channels") return;
      // Channel cards are already local. Keep the current topic and avoid
      // fetching the edition again when switching the mood.
      event.preventDefault();
      history.replaceState(history.state, "", link.href);
      tab.href = link.href;
      const forYou = document.querySelector('.watch-tabs a[href*="mode=foryou"]');
      if (forYou) forYou.href = "/watch?mode=foryou" + (key ? "&mood=" + key : "");
      grid.querySelector("[aria-current]")?.removeAttribute("aria-current");
      link.setAttribute("aria-current", "true");
      active = choice;
      labelButton();
      document.dispatchEvent(new Event("orysa:channel-mood"));
    };
    grid.append(link);
  }
  open.onclick = () => dialog.showModal();
  close.onclick = () => dialog.close();
  dialog.onclick = event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  };
  if (mode === "channels") document.querySelector(".channel-topics").prepend(open);
  else document.body.append(open);
  document.body.append(dialog);
})();
