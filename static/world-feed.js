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
    let tap, spinner, deadline, attempt = 0, resumeAt = 0;
    let buffering = false, timedOut = false;
    const recovery = document.createElement("div");
    recovery.className = "watch-media-error";
    const status = document.createElement("span");
    status.setAttribute("role", "status");
    const retry = document.createElement("button");
    retry.type = "button";
    retry.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4v6h6M3.6 10a8.5 8.5 0 1 1 .7 6"/></svg>';
    retry.append(uk ? "Повторити" : "Retry");
    recovery.append(status, retry);

    function refresh() {
      const full = slide.classList.contains("watch-framed");
      const failed = !!video.error || timedOut;
      video.controls = full;
      sound.hidden = play.hidden = full || failed;
      if (failed || buffering) {
        recovery.classList.toggle("waiting", !failed);
        const label = failed
          ? (timedOut ? (uk ? "Відео довго завантажується" : "Video is taking too long")
                      : (uk ? "Відео не завантажилося" : "Video could not load"))
          : (uk ? "Завантаження відео…" : "Loading video…");
        if (status.textContent !== label) status.textContent = label;
        retry.hidden = !failed;
        if (!recovery.isConnected) slide.append(recovery);
      } else recovery.remove();
      sound.setAttribute("aria-pressed", String(!video.muted));
      play.classList.toggle("is-playing", !video.paused);
      play.setAttribute("aria-label", video.paused ? (uk ? "Відтворити" : "Play") : (uk ? "Пауза" : "Pause"));
    }
    function settle() {
      clearTimeout(spinner);
      clearTimeout(deadline);
      spinner = deadline = null;
      buffering = timedOut = false;
      refresh();
    }
    function waitForFrame() {
      if (video.paused || video.error || deadline || timedOut) return;
      spinner = setTimeout(() => {
        buffering = true;
        refresh();
      }, 450);
      // Waiting and stalled may fire repeatedly. Keep the first deadline.
      deadline = setTimeout(() => {
        timedOut = true;
        refresh();
      }, 10000);
    }
    function requestPlay() {
      const id = ++attempt;
      video.play().catch(error => {
        if (id !== attempt || error.name === "AbortError") return;
        settle();
        if (!video.error) {
          video.controls = true;
          showToast(uk ? "Не вдалося відтворити відео" : "Could not play video", "error");
        }
      });
    }
    function toggle() {
      if (video.error || timedOut) return;
      if (!video.paused) return video.pause();
      requestPlay();
    }
    retry.addEventListener("click", () => {
      if (!video.error && !timedOut) return;
      clearTimeout(tap);
      const focused = document.activeElement === retry;
      resumeAt = video.currentTime || resumeAt;
      // Reuse the same element and source. This preserves captions, the
      // user's mute setting, and the existing native HLS fallback.
      settle();
      video.load();
      requestPlay();
      waitForFrame();
      refresh();
      if (focused) (video.controls ? video : play).focus({preventScroll:true});
    });
    video.addEventListener("loadedmetadata", () => {
      if (!resumeAt) return;
      const start = Number(video.dataset.trimStart) || 0;
      const end = Math.min(video.duration, Number(video.dataset.trimEnd) || Infinity);
      if (Number.isFinite(end) && end > start) {
        video.currentTime = resumeAt >= end ? start : Math.max(start, resumeAt);
      }
      resumeAt = 0;
    });
    for (const event of ["playing", "pause", "error", "ended"]) video.addEventListener(event, settle);
    video.addEventListener("waiting", waitForFrame);
    video.addEventListener("stalled", () => {
      if (video.readyState < HTMLMediaElement.HAVE_FUTURE_DATA) waitForFrame();
    });
    play.addEventListener("click", toggle);
    sound.addEventListener("click", () => {
      video.muted = !video.muted;
      if (!video.muted && video.paused) toggle();
    });
    // Let long press (2×), swiping and double taps (seek/like) keep priority.
    let down;
    video.addEventListener("pointerdown", () => { down = performance.now(); });
    video.addEventListener("click", event => {
      clearTimeout(tap);
      if (video.controls || event.detail > 1 || performance.now() - down > 420) return;
      tap = setTimeout(() => {
        const box = slide.getBoundingClientRect();
        if (!document.hidden && !video.controls && box.top <= innerHeight / 2 && box.bottom >= innerHeight / 2) toggle();
      }, 300);
    });
    video.addEventListener("dblclick", () => clearTimeout(tap));
    for (const type of ["play", "volumechange", "loadeddata", "emptied"]) video.addEventListener(type, refresh);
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
