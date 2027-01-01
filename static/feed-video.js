// Keep the feed quiet until a tap. The original video retains its captions,
// Studio edits, HLS fallback, native controls and full-screen gestures.
(() => {
  "use strict";
  const main = document.querySelector("main > .home-filters")?.parentElement;
  if (!main || location.pathname !== "/" || main.querySelector("#news-feed") || main.hasAttribute("data-clips-ready")) return;
  main.setAttribute("data-clips-ready","");
  const scope = new AbortController();
  const {signal} = scope;
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const playLabel = t("Відтворити відео","Play video");
  const togetherLabel = t("Дивитися разом","Watch together");
  let active, away = false;
  // Work with the original img node. Reissuing its URL would bypass the
  // browser's lazy loader, private response policy and image request queue.
  const near = new Set();
  const ahead = Math.min(640, Math.ceil(innerHeight * .75));
  function preparePhotos() {
    const net = navigator.connection;
    if (away || document.hidden || navigator.onLine === false || net?.saveData ||
        /2g|3g/.test(net?.effectiveType || "") || (net?.downlink > 0 && net.downlink < 1.5)) return;
    for (const photo of near) {
      if (!main.contains(photo)) { near.delete(photo); photos.unobserve(photo); continue; }
      const rect = photo.getBoundingClientRect();
      if (rect.bottom <= 0 || rect.top > innerHeight + ahead || !rect.width) continue;
      if (!photo.complete && rect.top >= innerHeight && active && !active.paused) continue;
      near.delete(photo);
      photos.unobserve(photo);
      if (!photo.complete) {
        // Only promote visible work. A single screen of lookahead uses
        // normal priority and never competes with an active video.
        if (rect.top < innerHeight) photo.fetchPriority = "high";

        photo.loading = "eager";
      }
      photo.decode?.().catch(() => {}); // Native error/alt rendering stays available.
    }
  }
  const photos = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) near.add(entry.target);
      else near.delete(entry.target);
    }
    preparePhotos();
  }, {rootMargin:"0px 0px " + ahead + "px"});
  document.addEventListener("visibilitychange", preparePhotos, {signal});
  window.addEventListener("online", preparePhotos, {signal});
  navigator.connection?.addEventListener?.("change",preparePhotos,{signal});
  const floating = video => video === document.pictureInPictureElement ||
    video === document.fullscreenElement || video.webkitDisplayingFullscreen;
  function pause() {
    if (!active) return;
    const video = active;
    active = null;
    visibility?.unobserve(video);
    if (!video.paused) video.pause();
    preparePhotos();
  }
  const visibility = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.target === active && entry.intersectionRatio < .01 && !floating(active)) pause();
    }
  }, {threshold:0.01});
  main.addEventListener("play", ({target}) => {
    if (target.paused || !target.matches(".feed-clip > video.post-video, .edition-film video")) return;
    if ((away || document.hidden) && !floating(target)) return target.pause();
    if (active && active !== target) pause();
    active = target;
    visibility?.observe(active);
  }, {capture:true,signal});
  main.addEventListener("pause", ({target}) => {
    if (active !== target || !target.paused) return;
    visibility?.unobserve(target);
    active = null;
    preparePhotos();
  }, {capture:true,signal});
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && active && !floating(active)) pause();
  }, {signal});
  for (const name of ["orysa:radio-play","orysa:ring","orysa:apple-player","recordstart"])
    document.addEventListener(name, pause, {capture:true,signal});
  window.addEventListener("pagehide", () => { away=true; pause(); }, {signal});
  window.addEventListener("pageshow", () => { away=false; }, {signal});

  function button(wrap, cls, label, path) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = cls;
    btn.setAttribute("aria-label", label);
    btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + path + '</svg>';
    wrap.append(btn);
    return btn;
  }
  function showLength(video) {
    const duration = video.closest(".feed-clip.clip-preview")?.querySelector(".clip-duration");
    if (!duration) return;
    // Reuse only metadata already available to the cover decoder or Studio.
    const start = Number(video.dataset.trimStart) || 0;
    const end = Number(video.dataset.trimEnd) || Infinity;
    const source = video.duration || Number(video.dataset.coverDuration) || Infinity;
    const length = (Math.min(source, end) - start) / (Number(video.dataset.speed) || 1);
    if (!Number.isFinite(length) || length <= 0) return;
    const seconds = Math.ceil(length);
    duration.textContent = Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2,"0");
  }
  function enhance(card) {
    const photo = card.querySelector(":scope > img.post-image");
    if (photo) {
      // The first eager photo and paginated posts bypass the global lazy
      // reveal pass. Give them the same pending state, including alt on error.
      if (!photo.complete && !photo.classList.contains("media-reveal")) {
        photo.classList.add("media-reveal");
        const ready = () => photo.classList.add("media-loaded");
        photo.addEventListener("load", ready, {once:true});
        photo.addEventListener("error", ready, {once:true});
      }
      photos?.observe(photo);
    }
    const video = card.querySelector(":scope > video.post-video, :scope > .video-wrap > video.post-video");
    if (!video?.controls || !video.paused || video.played.length || video.closest(".feed-clip")) return;
    let wrap = video.parentElement;
    if (wrap === card) {
      wrap = document.createElement("span");
      wrap.className = "video-wrap";
      video.before(wrap);
      wrap.append(video);
    }
    wrap.classList.add("feed-clip","clip-preview");
    video.playsInline = true;
    const play = button(wrap,"clip-play",playLabel,
      '<path fill="currentColor" d="M6.5 5.4a1.8 1.8 0 0 1 2.7-1.6l11 6.6a1.85 1.85 0 0 1 0 3.2l-11 6.6a1.8 1.8 0 0 1-2.7-1.6Z"/>');
    const duration = document.createElement("span");
    duration.className = "clip-duration";
    wrap.append(duration);
    showLength(video);

    if (window.orysaWatchTogether && /^post-\d+$/.test(card.id) && document.querySelector('meta[name="csrf-token"]')) {
      const invite = button(wrap,"clip-together",togetherLabel,
        '<g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="7.5" r="3.25"/><path d="M2 20v-1a6 6 0 0 1 9.5-4.9M15 4.5a3.25 3.25 0 0 1 0 6.2M15 14l6 3.5-6 3.5z"/></g>');
      invite.append(t("Разом","Together"));
      invite.onclick = () => {
        const title = card.querySelector(":scope > .post-body")?.textContent.trim();
        const menu = invite.closest("details");
        // After playback the invite lives inside the share disclosure. Its
        // summary stays visible once this action closes the menu.
        const returnFocus = menu?.querySelector(":scope > summary");
        if (window.orysaWatchTogether({kind:"clip",clip:"post:"+card.id.slice(5),title}, returnFocus)) {
          pause();
          if (menu) menu.open = false;
        }
      };
    }

    // Start in the original gesture, especially on iOS. Give focus and control
    // to the browser even if playback was denied, so the user can retry.
    function handoff() {
      if (!wrap.classList.contains("clip-preview")) return;
      if (!video.error) window.orysaHoldPoster?.(video);
      const focused = document.activeElement === play;
      // Keep shared viewing reachable after native controls take over.
      const invite = wrap.querySelector(".clip-together");
      const menu = card.querySelector(".share-menu-body");
      if (invite && menu) {
        invite.lastChild.textContent = togetherLabel;
        menu.prepend(invite);
      }
      // Soften the side gutters of a tall clip without cropping playback.
      // Reuse a decoded cover only, never fetch a second poster.
      if (video.poster.startsWith("data:image/jpeg")) {
        const fill = document.createElement("img");
        fill.className = "clip-ambience";
        fill.alt = "";
        fill.src = video.poster;
        wrap.prepend(fill);
      }
      video.controls = true;
      wrap.classList.remove("clip-preview");
      if (focused) video.focus({preventScroll:true});
    }
    play.onclick = () => {
      handoff();
      video.play().catch(() => {
        // Rejected autoplay/gesture promises may never dispatch a media error.
        if (video.paused) wrap.querySelector(".media-curtain")?.remove();
      });
    };
    video.addEventListener("play", handoff, {once:true});
    video.addEventListener("error", handoff, {once:true});
    video.controls = false;
  }
  main.querySelectorAll(":scope > article.card.post").forEach(enhance);
  const cards = new MutationObserver(records => {
    if (active && !main.contains(active)) pause();
    for (const {addedNodes,removedNodes} of records) {
      for (const node of removedNodes) {
        const photo = node.querySelector?.(":scope > img.post-image");
        if (photo) { near.delete(photo); photos?.unobserve(photo); }
      }
      for (const node of addedNodes) if (node.matches?.("article.card.post")) enhance(node);
    }
  });
  cards.observe(main,{childList:true});
  // One metadata observer for all pages, including posts appended later.
  const metadata = new MutationObserver(records => {
    for (const {target} of records) if (target.matches("video.post-video")) showLength(target);
  });
  metadata.observe(main,{subtree:true,attributes:true,attributeFilter:["data-cover-duration"]});
  window.addEventListener("orysa:depart", () => {
    away=true;
    pause();
    cards.disconnect();
    metadata.disconnect();
    visibility?.disconnect();
    photos?.disconnect();
    near.clear();
    scope.abort();
  }, {once:true});
})();
