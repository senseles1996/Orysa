// Keep Orysa's existing observer, captions, trim limits and keyboard navigation.
// In full-frame mode the same player exposes its complete native controls.
(() => {
  const feed = document.querySelector(".watch-page .watch-feed");
  if (!feed) return;
  const uk = document.documentElement.lang === "uk";
  const tab = document.querySelector('.bottom-nav a[href="/"]');
  if (tab) tab.setAttribute("aria-current", "location");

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

  const seen = new WeakSet();
  function connect(slide) {
    const video = slide.querySelector("video[data-autoplay-video]");
    const play = slide.querySelector(".watch-play");
    const sound = slide.querySelector(".watch-sound");
    if (!video || !play || !sound || !slide.querySelector(".watch-fit") || seen.has(video)) return;
    seen.add(video);
    // Reduced motion keeps the player paused. Decode a still only while in view.
    // bindVideoCover respects Save-Data and never seeks the actual player.
    if (!video.poster && matchMedia("(prefers-reduced-motion: reduce)").matches) {
      bindVideoCover(video, Number(video.dataset.trimStart) || 0.001);
    }
    const caption = slide.querySelector(".slide-body");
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
      const measure = () => {
        if (!caption.classList.contains("is-expanded"))
          expand.hidden = caption.scrollHeight <= caption.clientHeight + 2;
      };
      if (window.ResizeObserver) new ResizeObserver(measure).observe(caption);
      measure();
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
    let tap;
    const errorText = document.createElement("p");
    errorText.className = "watch-media-error";
    errorText.setAttribute("role", "status");
    function refresh() {
      const full = slide.classList.contains("watch-framed");
      const failed = !!video.error;
      video.controls = full;
      play.hidden = full || failed;
      sound.hidden = play.hidden || slide.hasAttribute("data-studio-film");
      if (failed && !full) {
        errorText.textContent = uk ? "Браузер не зміг відтворити відео" : "The browser could not play this video";
        if (!errorText.isConnected) slide.append(errorText);
      } else errorText.remove();
      sound.setAttribute("aria-pressed", String(!video.muted));
      play.classList.toggle("is-playing", !video.paused);
      play.setAttribute("aria-label", video.paused ? (uk ? "Відтворити" : "Play") : (uk ? "Пауза" : "Pause"));
    }
    function toggle() {
      if (!video.paused) return video.pause();
      video.play().catch(error => {
        if (!video.error && error.name !== "AbortError") {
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
    for (const type of ["play", "pause", "volumechange", "error", "loadeddata"]) video.addEventListener(type, refresh);
    new MutationObserver(refresh).observe(slide, {attributes: true, attributeFilter: ["class"]});
    refresh();
  }
  feed.querySelectorAll(".slide").forEach(connect);
  new MutationObserver(records => {
    for (const {addedNodes} of records) {
      for (const node of addedNodes) if (node.matches?.(".slide")) connect(node);
    }
  }).observe(feed, {childList:true});
})();
