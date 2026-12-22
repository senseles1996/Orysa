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
    const time = document.createElement("span");
    time.className = "watch-time";
    time.setAttribute("aria-hidden","true");
    slide.append(time);
    const tick = () => {
      const end = Math.min(Number(video.dataset.trimEnd) || Infinity, video.duration);
      if (!Number.isFinite(end)) return;
      const left = Math.ceil(Math.max(0,end - video.currentTime));
      const value = Math.floor(left / 60) + ":" + String(left % 60).padStart(2,"0");
      if (time.textContent !== value) time.textContent = value;
    };
    video.addEventListener("timeupdate",tick);
    video.addEventListener("durationchange",tick);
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
