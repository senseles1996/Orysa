// Keep Orysa's existing observer, captions, trim limits and keyboard navigation.
// In full-frame mode the same player exposes its complete native controls.
(() => {
  const feed = document.querySelector(".watch-page .watch-feed");
  if (!feed) return;
  const uk = document.documentElement.lang === "uk";
  const tab = document.querySelector('.bottom-nav a[href="/"]');
  if (tab) tab.setAttribute("aria-current", "location");

  // Two consecutive posts can belong to the same author. Keep only the
  // originating slide ID on this history entry, never a snapshot of a room.
  feed.addEventListener("click", event => {
    const link = event.target.closest("a.watch-world");
    if (!link || event.defaultPrevented || event.button || event.ctrlKey || event.metaKey ||
        event.shiftKey || event.altKey || link.target || link.origin !== location.origin) return;
    const id = link.closest(".slide")?.id;
    if (!id) return;
    try { history.replaceState({...history.state, watchRoomSlide: id}, ""); }
    catch { /* Native navigation and browser scroll restoration still work. */ }
  });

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
    let tap;
    const errorText = document.createElement("p");
    errorText.className = "watch-media-error";
    errorText.setAttribute("role", "status");
    function refresh() {
      const full = slide.classList.contains("watch-framed");
      const failed = !!video.error;
      video.controls = full;
      sound.hidden = play.hidden = full || failed;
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
