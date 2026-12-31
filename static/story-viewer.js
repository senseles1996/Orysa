// Keep the original media, captions, deletion and reporting forms intact.
(() => {
  "use strict";
  const main = document.querySelector("body.story-page > main");
  if (!main) return;
  const cards = Array.from(main.querySelectorAll(":scope > article.story-card"));
  if (!cards.length) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const rtl = document.documentElement.dir === "rtl";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const quiet = () => reduce.matches || document.documentElement.dataset.fluid === "off";
  const manual = () => quiet() || navigator.connection?.saveData;
  const rail = document.createElement("div");
  rail.className = "story-rail";
  rail.tabIndex = 0;
  rail.setAttribute("role", "group");
  rail.setAttribute("aria-label", t("Історії", "Stories"));
  const controls = document.createElement("div");
  controls.className = "story-controls";
  const button = (label, text, action) => {
    const node = document.createElement("button");
    node.type = "button";
    node.setAttribute("aria-label", label);
    node.textContent = text;
    node.addEventListener("click", action);
    return node;
  };
  const prev = button(t("Попередня історія","Previous story"), rtl ? "›" : "‹", () => go(index-1));
  const next = button(t("Наступна історія","Next story"), rtl ? "‹" : "›", () => go(index+1));
  const count = document.createElement("span");
  count.setAttribute("role", "status");
  controls.append(prev, count, next);

  const close = main.querySelector(":scope > p > a");
  close.setAttribute("aria-label", t("Закрити історію","Close story"));
  close.innerHTML = worldIcon("close");
  // Use the actual previous same-origin entry to retain feed position and
  // filters. Opening a shared link should never send the user off-site.
  const nav = window.navigation;
  const previous = nav?.canGoBack && nav.entries()[nav.currentEntry.index-1]?.url;
  const source = previous || (!nav && document.referrer);
  if (source) {
    const url = new URL(source);
    if (url.origin === location.origin && ["/","/messages"].includes(url.pathname)) {
      close.href = url.href;
      if (previous) close.addEventListener("click", event => {
        if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        nav.back().finished.catch(() => location.replace(close.href));
      });
    }
  }
  const segments = document.createElement("div");
  segments.className = "story-progress";
  segments.setAttribute("aria-hidden","true");
  const bars = cards.map(() => {
    const track = document.createElement("span");
    const fill = document.createElement("i");
    track.append(fill);
    segments.append(track);
    return fill;
  });
  const pause = button("", "", () => {
    paused = !paused;
    if (!paused && clock?.playState === "finished") clock.currentTime = 0;
    syncPlayback();
  });
  pause.className = "story-pause";
  const sound = button("", "", () => {
    muted = !muted;
    updateSound();
  });
  sound.className = "story-sound";
  const heading = main.querySelector("h1");
  const {previous:previousAuthor, next:nextAuthor} = heading.dataset;
  main.prepend(segments);
  heading.after(sound, pause, ...(cards.length > 1 ? [controls] : []));
  close.parentElement.className = "story-exit";
  cards[0].before(rail);
  rail.append(...cards);
  main.classList.add("story-ready");
  let index = -1, clock, media, paused = true, muted = true, touch;

  function updateSound() {
    sound.hidden = !(media instanceof HTMLVideoElement);
    if (sound.hidden) return;
    media.muted = muted;
    sound.setAttribute("aria-label", muted ? t("Увімкнути звук","Unmute") : t("Вимкнути звук","Mute"));
    sound.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3z"/><path d="' +
      (muted ? "M16 10l5 5m0-5-5 5" : "M16 9q3 3 0 6m3-9q6 6 0 12") + '"/></svg>';
  }
  function advance() {
    if (index + 1 < cards.length && !manual()) go(index+1);
    else { paused = true; syncPlayback(); }
  }
  function syncPlayback() {
    const active = cards[index];
    if (!active) return;
    const stop = paused || document.hidden || !!touch ||
      active.matches(":has(details[open], .story-reply:focus-within, .story-reply[aria-busy])");
    pause.setAttribute("aria-label", paused ? t("Відтворити","Play") : t("Пауза","Pause"));
    pause.innerHTML = paused ?
      '<svg aria-hidden="true" viewBox="0 0 24 24" fill="currentColor"><path d="M6 4l14 8-14 8Z"/></svg>' :
      '<svg aria-hidden="true" viewBox="0 0 24 24" fill="currentColor"><rect x="5" y="4" width="4" height="16" rx="1.5"/><rect x="15" y="4" width="4" height="16" rx="1.5"/></svg>';
    if (!stop && !clock && media instanceof HTMLImageElement && media.complete && media.naturalWidth) {
      clock = bars[index].animate([{transform:"scaleX(0)"},{transform:"scaleX(1)"}],
                                  {duration:6500,fill:"forwards"});
      clock.onfinish = advance;
    } else if (clock && clock.playState !== "finished") {
      if (stop) clock.pause();
      else clock.play();
    }
    if (!(media instanceof HTMLVideoElement)) return;
    const video = media;
    if (stop) video.pause();
    else video.play().catch(error => {
      if (video !== media || error.name === "AbortError") return;
      paused = true;
      syncPlayback();
    });
  }

  // A tiny copy of the decoded frame softly fills the unused space. Never
  // crop the foreground, request the URL twice or decode a second video.
  function ready(item) {
    const card = cards[index];
    if (!item || media !== item || card.querySelector(".story-halo")) return;
    const halo = document.createElement("canvas");
    halo.className = "story-halo";
    halo.width = 24;
    halo.height = 40;
    halo.setAttribute("aria-hidden","true");
    halo.getContext("2d")?.drawImage(item,0,0,24,40);
    card.prepend(halo);
    if (item instanceof HTMLImageElement) syncPlayback();
  }
  function failure(item) {
    if (media !== item) return;
    paused = true;
    syncPlayback();
    const card = cards[index];
    if (card.querySelector(".story-error")) return;
    const retry = button(t("Спробувати ще раз","Retry"), t("Оновити історію","Reload story"), () => {
      history.replaceState(history.state, "", "#"+card.id);
      location.reload();
    });
    retry.className = "story-error";
    card.append(retry);
  }

  function bindActions(card) {
    card.querySelector(".story-actions").hidden = false;
    const id = card.id.slice("story-".length);
    const like = card.querySelector(".story-like");
    like?.addEventListener("click", async () => {
      if (like.disabled) return;
      like.disabled = true;
      try {
        const liked = like.getAttribute("aria-pressed") !== "true";
        const data = await postJson("/stories/"+id+"/like", {liked}, AbortSignal.timeout(10000));
        if (!data.ok || data.liked !== liked) throw new Error();
        like.setAttribute("aria-pressed", String(liked));
        if (liked && !quiet()) chatPulse();
      } catch { showToast(t("Не вдалося оновити вподобання","Could not update like"), "error"); }
      finally { like.disabled = false; }
    });
    const form = card.querySelector(".story-reply");
    let pending;
    form?.addEventListener("submit", async event => {
      event.preventDefault();
      const input = form.elements.body;
      const text = input.value.trim();
      if (!text || pending?.busy) return;
      // A timeout can follow a committed message. Retry identical text using
      // the same receipt instead of delivering a second copy.
      if (pending?.text !== text) pending = {text,id:newMessageId()};
      pending.busy = true;
      form.setAttribute("aria-busy","true");
      input.readOnly = true;
      try {
        const when = card.querySelector(".muted").textContent;
        const body = t("Відповідь на історію","Reply to story")+" · "+when+"\n"+text;
        const data = await postJson(form.action, {body, client_message_id:pending.id}, AbortSignal.timeout(12000));
        if (!data.ok) throw new Error();
        input.value = "";
        input.blur();
        pending = null;
        showToast(t("Відповідь надіслано в чат","Reply sent in chat"));
      } catch {
        pending.busy = false;
        showToast(t("Надсилання не підтверджено","Send not confirmed"),"error");
      } finally {
        input.readOnly = false;
        form.removeAttribute("aria-busy");
        syncPlayback();
      }
    });
    form?.addEventListener("focusin", syncPlayback);
    form?.addEventListener("focusout", () => queueMicrotask(syncPlayback));
    card.querySelector("details")?.addEventListener("toggle",syncPlayback);
  }

  cards.forEach((card, i) => {
    bindActions(card);
    const item = card.querySelector(".post-image");
    if (!item) return;
    item.addEventListener("error", () => failure(item));
    if (item instanceof HTMLImageElement) {
      item.addEventListener("load", () => ready(item));
      return;
    }
    item.autoplay = item.loop = item.controls = false;
    item.pause();
    item.addEventListener("play", () => { if (media !== item) item.pause(); });
    item.addEventListener("loadeddata", () => ready(item));
    item.addEventListener("timeupdate", () => {
      if (media === item && Number.isFinite(item.duration) && item.duration > 0) {
        bars[i].style.transform = "scaleX(" + item.currentTime/item.duration + ")";
      }
    });
    item.addEventListener("ended", () => { if (item === media) advance(); });
  });

  function update() {
    const current = Math.min(cards.length-1, Math.round(Math.abs(rail.scrollLeft) / rail.clientWidth) || 0);
    if (current === index) return;
    if (clock) { clock.onfinish = null; clock.cancel(); clock = null; }
    media?.pause?.();
    cards[index]?.querySelector(".story-halo")?.remove();
    index = current;
    cards.forEach((card,i) => {
      card.inert = index !== i;
      bars[i].style.transform = i < index ? "scaleX(1)" : "scaleX(0)";
    });
    count.textContent = (index+1) + " / " + cards.length;
    prev.setAttribute("aria-disabled", String(index === 0 && !previousAuthor));
    next.setAttribute("aria-disabled", String(index === cards.length-1 && !nextAuthor));
    media = cards[index].querySelector(".post-image");
    paused = manual();
    if (media instanceof HTMLImageElement) media.loading = "eager";
    if (media instanceof HTMLVideoElement) {
      if (media.readyState) media.currentTime = 0;
      if (!navigator.connection?.saveData) media.preload = "auto";
    }
    updateSound();
    if (!media || media.error || (media.complete && !media.naturalWidth)) failure(media);
    else if (media.complete || media.readyState >= 2) ready(media);
    syncPlayback();
  }
  function go(i, instant = false) {
    if (i < 0 || i >= cards.length) {
      const target = i < 0 ? previousAuthor : nextAuthor;
      if (target && !instant) location.replace(target);
      return;
    }
    rail.scrollTo({left:(rtl ? -1 : 1)*i*rail.clientWidth, behavior:instant || quiet() ? "instant" : "smooth"});
    if (instant || quiet()) update();
  }
  function openStory() {
    const target = cards.findIndex(card => card.id && "#" + card.id === location.hash);
    if (target >= 0) go(target,true);
    else update();
  }
  rail.addEventListener("scroll",update,{passive:true});
  rail.addEventListener("click",event => {
    if (!event.target.matches(".post-image") || !event.detail) return;
    const box = rail.getBoundingClientRect();
    const fraction = (event.clientX - box.left)/box.width;
    if (fraction > .35 && fraction < .65) pause.click();
    else go(index + ((fraction < .5) !== rtl ? -1 : 1));
  });
  rail.addEventListener("touchstart",event => {
    if (event.touches.length !== 1 || !event.target.matches(".post-image")) return;
    const {clientX:x,clientY:y} = event.touches[0];
    touch = {x,y,dy:0,index};
    syncPlayback();
  },{passive:true});
  rail.addEventListener("touchmove",event => {
    if (!touch) return;
    if (event.touches.length !== 1) return release();
    const dx = event.touches[0].clientX - touch.x;
    const dy = event.touches[0].clientY - touch.y;
    if (Math.abs(dx) > 10 && Math.abs(dx) >= Math.abs(dy)) {
      // Native snap owns ordinary swipes. Only an outward swipe that
      // started at the edge of this author's rail can change author.
      const forward = (dx < 0) !== rtl;
      const atEdge = forward ? touch.index === cards.length-1 && nextAuthor :
        touch.index === 0 && previousAuthor;
      if (!atEdge || !event.cancelable || touch.x < 22 || touch.x > innerWidth-22) return release();
      event.preventDefault();
      touch.neighbor = Math.abs(dx) >= 68 ? atEdge : null;
      return;
    }
    touch.neighbor = null;
    touch.dy = Math.max(0,dy);
    if (!quiet()) rail.style.translate = "0 "+Math.min(110,touch.dy*.5)+"px";
  },{passive:false});
  function release(event) {
    if (!touch) return;
    const closeNow = touch.dy > 78 && event?.type === "touchend";
    const neighbor = event?.type === "touchend" && touch.neighbor;
    touch = null;
    rail.style.removeProperty("translate");
    if (closeNow || neighbor) {
      if (event.cancelable) event.preventDefault();
      if (neighbor) location.replace(neighbor);
      else close.click();
    } else syncPlayback();
  }
  rail.addEventListener("touchcancel",release);
  rail.addEventListener("touchend",release,{passive:false});
  document.addEventListener("keydown",event => {
    if (event.key === "Escape") {
      const details = cards[index]?.querySelector("details[open]");
      if (details) details.open = false;
      else if (event.target.matches("input,select")) event.target.blur();
      else if (!document.querySelector("dialog[open]")) close.click();
      return;
    }
    if (event.target.matches("input,select,textarea") || event.altKey || event.metaKey || event.ctrlKey) return;
    const step = rtl ? -1 : 1;
    const targets = {ArrowRight:index+step, ArrowLeft:index-step, Home:0, End:cards.length-1};
    if (!Object.hasOwn(targets,event.key)) return;
    event.preventDefault();
    go(targets[event.key]);
  });
  // iOS resizes the visual viewport alone when the keyboard opens.
  const viewport = window.visualViewport;
  function placeReply() {
    if (viewport?.scale === 1 && main.contains(document.activeElement) &&
        document.activeElement.matches("input,select")) {
      main.style.setProperty("--story-height",viewport.height+"px");
      main.style.top = viewport.offsetTop+"px";
    } else {
      main.style.removeProperty("--story-height");
      main.style.removeProperty("top");
    }
  }
  viewport?.addEventListener("resize",placeReply);
  viewport?.addEventListener("scroll",placeReply);
  main.addEventListener("focusin",placeReply);
  main.addEventListener("focusout",() => queueMicrotask(placeReply));
  document.addEventListener("visibilitychange",syncPlayback);
  window.addEventListener("hashchange",openStory);
  window.addEventListener("resize", () => go(index,true));
  openStory();
})();
