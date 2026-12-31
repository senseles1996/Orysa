// Shared media belongs to this conversation. Fetch only the requested tab.
// Links lead to the actual message, including when it predates the current page.
(() => {
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const tools = document.querySelector("dialog.chat-tools");
  const saved = tools?.querySelector('.dm-shortcuts a[href*="saved=1"]');
  if (!box || !saved || document.querySelector(".assistant-chips") || !tools.showModal) return;

  const thread = saved.pathname;
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const locale = t("uk-UA", "en-US");
  const title = t("Медіа й файли", "Media & files");
  const person = document.querySelector(".conversation-head .author-name")?.textContent.trim() || box.dataset.pollUser;
  const tabs = {
    photos: [t("Фото","Photos"),t("Тут з’являться фото з цієї розмови.","Photos shared in this chat will appear here.")],
    video: [t("Відео","Video"),t("Тут з’являться відеоповідомлення.","Video messages will appear here.")],
    voice: [t("Голосові","Voice"),t("Тут з’являться голосові повідомлення.","Voice messages will appear here.")],
    files: [t("Файли","Files"),t("Тут з’являться файли з цієї розмови.","Files shared in this chat will appear here.")],
    hidden: [t("Приховані","Hidden"),t("Тут з’являться вкладення, які ти приховаєш із галереї.","Attachments you hide from your gallery will appear here.")]
  };
  const glyphs = {
    photos:"M6 3h12q3 0 3 3v12q0 3-3 3H6q-3 0-3-3V6q0-3 3-3Zm-3 13 5-5 6 6 3-3 4 4M16 7a1.4 1.4 0 1 1 0 2.8A1.4 1.4 0 0 1 16 7Z",
    video:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0Zm-11-4 6 4-6 4Z",
    voice:"M3 10v4m4.5-7v10M12 3v18m4.5-14v10M21 10v4",
    files:"M7 3h7l5 5v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm6 0v6h6m-10 4h6m-6 4h4",
    hidden:"M3 3l18 18M8 5.6Q10 5 12 5c6 0 10 7 10 7a20 20 0 0 1-3 4M5.5 7.5A20 20 0 0 0 2 12s4 7 10 7q2 0 4-.8M10 10a3 3 0 0 0 4 4",
    restore:"M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Zm7 0a3 3 0 1 0 6 0 3 3 0 0 0-6 0Z",
    play:"M8 5v14l11-7Z",
    pause:"M9 5v14m6-14v14",
    prev:"M14 5l-7 7 7 7",
    next:"M10 5l7 7-7 7",
    sound:"M3 9h4l5-4v14l-5-4H3Zm13 0q3 3 0 6m3-9q5 6 0 12",
    muted:"M3 9h4l5-4v14l-5-4H3Zm13 0 6 6m0-6-6 6",
    check:"m5 12 4 4L19 6",
    close:"m6 6 12 12M6 18 18 6"
  };
  function icon(key) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns,"svg");
    const path = document.createElementNS(ns,"path");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    path.setAttribute("d",glyphs[key]);
    svg.append(path);
    return svg;
  }
  function node(tag, cls, label) {
    const el = document.createElement(tag);
    el.className = cls;
    if (tag === "button") el.type = "button";
    if (label) el.textContent = label;
    return el;
  }
  const launch = node("button","dm-item gallery-open",t("Медіа","Media"));
  launch.setAttribute("aria-label",title);
  launch.setAttribute("aria-haspopup","dialog");
  launch.prepend(icon("photos"));
  saved.after(launch);

  const dialog = node("dialog","chat-gallery");
  dialog.setAttribute("aria-label",title);
  const heading = node("div","gallery-heading");
  const labels = node("div","gallery-labels");
  labels.append(node("h2","",title), node("p","",person));
  const close = node("button","gallery-close");
  close.setAttribute("aria-label",t("Закрити","Close"));
  close.append(icon("close"));
  heading.append(labels,close);
  const tablist = node("div","gallery-tabs");
  tablist.setAttribute("role","tablist");
  tablist.setAttribute("aria-label",title);
  const panel = node("div","gallery-panel");
  panel.id = "gallery-panel";
  panel.setAttribute("role","tabpanel");
  const groups = node("div","gallery-groups");
  const status = node("div","gallery-status");
  status.setAttribute("role","status");
  const more = node("button","gallery-more");
  const hint = node("p","gallery-hint",t("Приховано лише у твоїй галереї. Оригінали залишаються в розмові.",
    "Hidden only in your gallery. The original messages stay in the conversation."));
  hint.hidden = true;
  const feedback = node("div","gallery-feedback");
  feedback.setAttribute("role","status");
  panel.append(hint,groups,status,more);
  dialog.append(heading,tablist,panel,feedback);
  document.body.append(dialog);

  const month = new Intl.DateTimeFormat(locale,{month:"long",year:"numeric"});
  const day = new Intl.DateTimeFormat(locale,{day:"numeric",month:"long",year:"numeric"});
  const clock = new Intl.DateTimeFormat(locale,{hour:"2-digit",minute:"2-digit"});
  const size = new Intl.NumberFormat(locale,{maximumFractionDigits:1});
  let kind, request, next, pages, returnTarget, denied = false;
  // A deletion can arrive via chat polling while an older media response is in flight.
  const removed = new Set();
  function visibilityButton(row) {
    const hidden = kind === "hidden";
    const button = node("button","gallery-visibility");
    button.title = hidden ? t("Повернути в галерею","Restore to gallery") : t("Приховати з галереї","Hide from gallery");
    button.setAttribute("aria-label",button.title);
    button.setAttribute("aria-haspopup","dialog");
    button.append(icon(hidden ? "restore" : "hidden"));
    button.onclick = () => ask(row, !hidden);
    return button;
  }
  // Preload only visible thumbnails, and only in the Video tab. The
  // Hidden tab deliberately waits for an explicit tap before fetching.
  function unloadThumb(thumb) {
    if (!thumb.hasAttribute("src")) return;
    thumb.removeAttribute("src");
    thumb.load();
  }
  const thumbs = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const {target,isIntersecting} of entries) {
      if (!dialog.open || !groups.contains(target)) continue;
      if (isIntersecting) target.src = "/attach/" + target.closest(".gallery-item").dataset.id + "#t=0.07";
      else unloadThumb(target);
    }
  }, {root:panel});
  function resetGroups() {
    thumbs?.disconnect();
    groups.querySelectorAll(".gallery-thumb").forEach(unloadThumb);
    groups.replaceChildren();
  }
  function render(item) {
    if (!Number.isSafeInteger(item.id) || item.id <= 0 || removed.has(item.id)) return;
    if (groups.querySelector('.gallery-item[data-id="' + item.id + '"]')) return;
    if (!Object.hasOwn(tabs,item.kind) || item.kind === "hidden" ||
        (item.kind !== kind && kind !== "hidden")) return;
    const date = new Date(item.created_at);
    if (!Number.isFinite(date.getTime())) return;
    const dateLabel = (kind === "photos" ? month : day).format(date);
    let section = groups.lastElementChild;
    if (section?.firstElementChild.textContent !== dateLabel) {
      section = node("section","gallery-group");
      section.append(node("h3","",dateLabel));
      groups.append(section);
    }
    const link = node("a","gallery-item");
    link.href = thread + "?around=" + item.id + "#msg-" + item.id;
    link.dataset.id = item.id;
    link.dataset.date = item.created_at;
    link.classList.toggle("mine",!!item.mine);
    const sender = item.mine ? t("Ти","You") : person;
    const detail = [sender, clock.format(date)];
    let name = item.name;
    const photo = item.kind === "photos";
    if (photo) {
      const img = node("img","");
      img.loading = "lazy";
      img.decoding = "async";
      img.alt = name || t("Фото","Photo");
      img.draggable = false;
      img.onerror = () => { img.replaceWith(icon("photos")); link.removeAttribute("aria-haspopup"); };
      img.src = "/attach/" + item.id;
      link.setAttribute("aria-haspopup","dialog");
      link.append(img);
      name ||= t("Фото","Photo");
    } else {
      const badge = node("span","gallery-badge");
      badge.dataset.type = item.kind;
      badge.append(icon(item.kind));
      link.append(badge);
      if (item.kind === "files") {
        name ||= t("Файл","File");
        if (item.bytes > 0) detail.push(item.bytes >= 1048576
          ? size.format(item.bytes / 1048576) + t(" МБ"," MB")
          : Math.ceil(item.bytes / 1024) + t(" КБ"," KB"));
      } else {
        name = item.kind === "video" ? t("Відеоповідомлення","Video message") : t("Голосове повідомлення","Voice message");
        if (item.seconds > 0) detail.push(Math.floor(item.seconds / 60) + ":" + String(item.seconds % 60).padStart(2,"0"));
      }
    }
    if (item.kind === "video") {
      link.classList.add("is-circle");
      link.setAttribute("aria-haspopup","dialog");
      name = t("Відеокружечок","Video note");
      const duration = item.name?.match(/(\d+:\d{2})$/)?.[0];
      if (!item.seconds && duration) detail.push(duration);
      if (thumbs && kind === "video") {
        const thumb = node("video","gallery-thumb");
        thumb.muted = true;
        thumb.playsInline = true;
        thumb.disablePictureInPicture = true;
        thumb.preload = "metadata";
        thumb.setAttribute("aria-hidden","true");
        link.firstElementChild.prepend(thumb);
        thumbs.observe(thumb);
      }
    }
    const action = item.kind === "video" ? t("Відтворити","Play") : photo ? t("Відкрити фото","Open photo") : t("До повідомлення","Go to message");
    link.setAttribute("aria-label",[action,name,day.format(date),...detail].join(" · "));
    if (kind === "photos") {
      section.append(link);
    } else {
      const copy = node("span","gallery-copy");
      const filename = node("strong","",name);
      filename.dir = "auto";
      const caption = kind === "video" ? [clock.format(date),...detail.slice(2)] : detail;
      copy.append(filename,node("small","",caption.join(" · ")));
      link.append(copy);
      const wrap = node("div","gallery-row");
      wrap.append(link,visibilityButton(link));
      section.append(wrap);
    }
  }
  function empty() {
    if (!groups.childElementCount && !next) status.replaceChildren(icon(kind),node("span","",tabs[kind][1]));
  }

  async function load() {
    if (denied || !dialog.open || request) return;
    const current = request = new AbortController();
    const timeout = setTimeout(() => current.abort(),12000);
    const url = new URL(thread + "/media",location.origin);
    url.searchParams.set("kind",kind);
    if (next) url.searchParams.set("before",next);
    status.textContent = t("Завантаження…","Loading…");
    more.disabled = true;
    groups.setAttribute("aria-busy","true");
    try {
      const response = await fetch(url,{cache:"no-store",credentials:"same-origin",signal:current.signal});
      if (current !== request) return;
      if (response.status === 423) return lockConversation();
      if (response.redirected || [401,403].includes(response.status)) {
        box.dispatchEvent(new Event("chatdenied"));
        return;
      }
      if (!response.ok) throw new Error();
      const data = await response.json();
      if (current !== request) return;
      for (const item of data.items) render(item);
      pages++;
      next = Number.isSafeInteger(data.next) && data.next > 0 && (!next || data.next < next) ? data.next : null;
      more.hidden = !next;
      more.textContent = t("Показати ще","Show more");
      status.replaceChildren();
      empty();
    } catch {
      if (current !== request) return;
      status.textContent = t("Не вдалося завантажити вкладення.","Couldn’t load attachments.");
      more.hidden = false;
      more.textContent = t("Повторити","Retry");
      return;
    } finally {
      clearTimeout(timeout);
      if (current === request) {
        request = null;
        more.disabled = false;
        groups.removeAttribute("aria-busy");
      }
    }
    // Retain the return target through failures of any page. Retry must
    // continue paging toward the original attachment, not reopen at the top.
    if (returnTarget) {
      if (next && pages < returnTarget.pages) return load();
      const restore = returnTarget;
      returnTarget = null;
      panel.scrollTop = restore.scroll;
      const selected = groups.querySelector('[data-id="' + Number(restore.id) + '"]');
      if (selected) {
        selected.focus({preventScroll:true});
        const area = panel.getBoundingClientRect(), rect = selected.getBoundingClientRect();
        if (rect.top >= area.bottom || rect.bottom <= area.top) selected.scrollIntoView({block:"center"});
      }
    }
  }
  function choose(key, restore) {
    hint.hidden = key !== "hidden";
    request?.abort();
    request = null;
    kind = key;
    next = null;
    pages = 0;
    // A manual tab change discards the previous tab's pending return.
    returnTarget = restore || null;
    for (const tab of tablist.children) {
      const selected = tab.dataset.kind === kind;
      tab.setAttribute("aria-selected",String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
    panel.setAttribute("aria-labelledby","gallery-" + kind);
    panel.dataset.active = kind;
    resetGroups();
    more.hidden = true;
    panel.scrollTop = 0;
    load();
  }
  for (const [key,[label]] of Object.entries(tabs)) {
    const tab = node("button","gallery-tab",label);
    tab.prepend(icon(key));
    tab.id = "gallery-" + key;
    tab.dataset.kind = key;
    tab.setAttribute("role","tab");
    tab.setAttribute("aria-controls",panel.id);
    tab.onclick = () => { if (kind !== key) choose(key); };
    tablist.append(tab);
  }
  tablist.onkeydown = e => {
    const items = [...tablist.children];
    const i = items.indexOf(e.target);
    const index = {Home:0,End:items.length-1,ArrowRight:(i+1)%items.length,ArrowLeft:(i+items.length-1)%items.length}[e.key];
    if (!Number.isInteger(index)) return;
    e.preventDefault();
    items[index].focus();
    items[index].click();
  };
  more.onclick = () => load();
  function pauseThread() {
    for (const media of box.querySelectorAll("audio,video")) if (!media.paused) media.pause();
  }
  function open(restore) {
    if (denied) return;
    pauseThread();
    tools.close();
    if (!dialog.open) dialog.showModal();
    choose(restore?.kind || "photos",restore);
  }
  launch.onclick = () => open();
  close.onclick = () => dialog.close();
  dialog.onclick = e => {
    if (e.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
  };
  function clear() {
    request?.abort();
    request = null;
    returnTarget = null;
    removed.clear();
    confirmation?.close();
    preview?.viewer.querySelector("video")?.pause();
    preview?.viewer.close();
    clearTimeout(feedbackTimer);
    feedback.replaceChildren();
    resetGroups();
    status.replaceChildren();
  }
  dialog.onclose = () => {
    clear();
    document.querySelector(".chat-more")?.focus({preventScroll:true});
    box.dispatchEvent(new Event("galleryclosed"));
  };
  // Reuse the chat viewer and its swipe, magnification and keyboard controls.
  let jumping = false;
  let preview;
  dialog.addEventListener("gallerypreview", ({detail:{viewer,row}}) => {
    if (!groups.contains(row)) return;
    if (preview?.viewer !== viewer) {
      viewer.addEventListener("close", () => { if (preview?.viewer === viewer) preview = null; },{once:true});
    }
    preview = {viewer,row};
    const toggle = visibilityButton(row);
    const previous = viewer.querySelector(".gallery-visibility");
    if (previous) previous.replaceWith(toggle);
    else viewer.querySelector(".photo-top").append(toggle);
  });
  // A single player for the selected result. Do not fetch the adjacent clips
  // or start another one when this one ends. Links still point at the chat.
  function openCircle(start) {
    if (preview || denied || !dialog.open || !groups.contains(start)) return;
    const viewer = node("dialog","gallery-circle");
    viewer.setAttribute("aria-label",t("Відеокружечок","Video note"));
    const info = node("div","gallery-heading");
    const labels = node("div","gallery-labels");
    const sender = node("strong","");
    const when = node("small","");
    labels.append(sender,when);
    const count = node("span","circle-count");
    const control = (cls, key, label) => {
      const b = node("button",cls);
      b.setAttribute("aria-label",label);
      b.append(icon(key));
      return b;
    };
    const dismiss = control("circle-dismiss","close",t("Закрити","Close"));
    dismiss.onclick = () => viewer.close();
    info.append(labels,count,dismiss);
    const stage = node("div","circle-stage");
    const disc = node("div","circle-disc");
    const video = node("video","");
    video.playsInline = true;
    video.loop = false;
    video.disablePictureInPicture = true;
    video.disableRemotePlayback = true;
    const playLabel = t("Відтворити","Play"), pauseLabel = t("Призупинити","Pause");
    const play = control("circle-play","play",playLabel);
    const message = node("span","circle-message");
    message.setAttribute("role","status");
    disc.append(video,play);
    stage.append(disc,message);
    const footer = node("div","circle-footer");
    const bar = node("div","circle-scrub");
    const time = node("span","");
    const seek = node("input","circle-seek");
    seek.type = "range";
    seek.min = 0;
    seek.max = 1000;
    seek.setAttribute("aria-label",t("Позиція відео","Video position"));
    const sound = control("circle-sound","sound","");
    bar.append(time,seek,sound);
    const nav = node("div","circle-nav");
    const prev = control("circle-prev","prev",t("Попередній кружечок","Previous video note"));
    const later = control("circle-next","next",t("Наступний кружечок","Next video note"));
    const jump = node("button","circle-jump",t("До повідомлення","Go to message"));
    nav.append(prev,jump,later);
    footer.append(bar,nav);
    viewer.append(info,stage,footer);
    let current, going = false;
    const items = () => [...groups.querySelectorAll(".gallery-item.is-circle")];
    function updateNav() {
      const rows = items(), index = rows.indexOf(current);
      count.textContent = (index+1)+" / "+rows.length;
      prev.hidden = later.hidden = count.hidden = rows.length < 2;
      prev.disabled = index <= 0;
      later.disabled = index === rows.length-1;
    }
    const stamp = seconds => Math.floor(seconds/60)+":"+String(Math.floor(seconds%60)).padStart(2,"0");
    function syncTime() {
      const length = video.duration;
      seek.disabled = !Number.isFinite(length) || length <= 0;
      const f = seek.disabled ? 0 : video.currentTime / length;
      seek.value = Math.round(1000*f);
      seek.style.setProperty("--played",100*f+"%");
      disc.style.setProperty("--progress",f+"turn");
      time.textContent = stamp(video.currentTime)+" / "+(seek.disabled ? "–:––" : stamp(Math.max(1,Math.round(length))));
      seek.setAttribute("aria-valuetext",time.textContent);
    }
    seek.oninput = () => {
      if (!seek.disabled) video.currentTime = seek.valueAsNumber * video.duration/1000;
      syncTime();
    };
    video.ontimeupdate = video.onloadedmetadata = video.ondurationchange = syncTime;
    function syncPlay() {
      const active = !video.paused && !video.ended && !video.error;
      play.setAttribute("aria-label",video.error ? t("Повторити","Retry") : active ? pauseLabel : playLabel);
      play.replaceChildren(icon(active ? "pause" : "play"));
      disc.classList.toggle("playing",active);
    }
    function syncSound() {
      sound.setAttribute("aria-label",video.muted ? t("Увімкнути звук","Unmute") : t("Вимкнути звук","Mute"));
      sound.replaceChildren(icon(video.muted ? "muted" : "sound"));
    }
    sound.onclick = () => { video.muted = !video.muted; syncSound(); };
    video.onvolumechange = syncSound;
    syncSound();
    video.onpause = video.onended = syncPlay;
    video.onplay = () => {
      if (!viewer.open || document.hidden || confirmation) return video.pause();
      pauseThread();
      syncPlay();
    };
    video.onwaiting = () => { message.textContent = t("Завантаження…","Loading…"); };
    video.onplaying = video.oncanplay = () => { message.textContent = ""; };
    video.onerror = () => {
      if (!viewer.open) return;
      message.textContent = t("Не вдалося відкрити. Торкнися для повтору.","Can’t open. Tap to retry.");
      syncPlay();
    };
    function startVideo() {
      if (document.hidden || !viewer.open || confirmation) return;
      const selected = current;
      if (video.error) video.load();
      else if (video.ended) video.currentTime = 0;
      video.play().catch(err => {
        if (selected !== current || !viewer.open || err.name === "AbortError") return;
        if (!video.error) message.textContent = t("Торкнися, щоб відтворити","Tap to play");
        syncPlay();
      });
    }
    function select(row) {
      if (!row || !groups.contains(row) || current === row) return;
      video.pause();
      current = row;
      const date = new Date(current.dataset.date);
      sender.textContent = current.classList.contains("mine") ? t("Ти","You") : person;
      when.textContent = day.format(date)+" · "+clock.format(date);
      const toggle = visibilityButton(current);
      toggle.addEventListener("click", () => video.pause(), {capture:true});
      info.querySelector(".gallery-visibility")?.remove();
      dismiss.before(toggle);
      preview = {viewer,row:current,updateNav};
      updateNav();
      video.src = "/attach/"+current.dataset.id;
      message.textContent = "";
      syncPlay();
      syncTime();
      startVideo();
    }
    function step(by) {
      const rows = items();
      select(rows[rows.indexOf(current)+by]);
    }
    prev.onclick = () => step(-1);
    later.onclick = () => step(1);
    jump.onclick = () => { going = true; viewer.close(); };
    viewer.onkeydown = e => {
      if (e.target === seek || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        e.preventDefault();
        step(e.key === "ArrowLeft" ? -1 : 1);
      }
    };
    let origin, swiped;
    play.onpointerdown = e => {
      swiped = false;
      if (!e.isPrimary) return;
      origin = e;
      try { play.setPointerCapture(e.pointerId); } catch {}
    };
    play.onpointerup = e => {
      if (e.pointerId !== origin?.pointerId) return;
      const dx = e.clientX-origin.clientX, dy = e.clientY-origin.clientY;
      origin = null;
      if (Math.abs(dx) < 56 || Math.abs(dx) < Math.abs(dy)*1.5) return;
      swiped = true;
      step(dx < 0 ? 1 : -1);
    };
    play.onpointercancel = () => { origin = null; };
    play.onclick = e => {
      if (swiped && e.detail) return;
      if (video.paused || video.error) startVideo();
      else video.pause();
    };
    const lifetime = new AbortController();
    const opts = {signal:lifetime.signal};
    document.addEventListener("visibilitychange",() => { if (document.hidden) video.pause(); },opts);
    box.addEventListener("play",() => video.pause(),{...opts,capture:true});
    viewer.onclose = () => {
      lifetime.abort();
      video.pause();
      video.removeAttribute("src");
      video.load();
      viewer.remove();
      if (preview?.viewer === viewer) preview = null;
      if (denied || !dialog.open || !groups.contains(current)) return;
      current.focus({preventScroll:true});
      if (going) current.dispatchEvent(new Event("galleryjump",{bubbles:true}));
      else current.scrollIntoView({block:"nearest"});
    };
    document.body.append(viewer);
    viewer.showModal();
    select(start);
  }
  groups.addEventListener("galleryjump", e => {
    jumping = true;
    try { e.target.click(); } finally { jumping = false; }
  });
  groups.addEventListener("click",e => {
    const row = e.target.closest(".gallery-item");
    if (!row || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || e.button) return;
    if (!jumping && row.classList.contains("is-circle")) {
      e.preventDefault();
      openCircle(row);
      return;
    }
    const img = row.querySelector("img");
    if (img && !jumping) {
      e.preventDefault();
      box.dispatchEvent(new CustomEvent("galleryphoto",{detail:img}));
      return;
    }
    // Keep only numeric position and tab, never filenames or media responses.
    const chatGallery = {kind,pages,scroll:panel.scrollTop,id:Number(row.dataset.id)};
    try {
      const url = new URL(location.href);
      url.searchParams.set("gallery","1");
      history.replaceState({...history.state,chatGallery},"",url);
    } catch {}
  });
  window.addEventListener("pagehide",clear);
  function restoreGallery(event) {
    const restore = history.state?.chatGallery;
    if (restore && Object.hasOwn(tabs,restore.kind)) {
      try {
        const state = {...history.state};
        delete state.chatGallery;
        const url = new URL(location.href);
        url.searchParams.delete("gallery");
        history.replaceState(state,"",url);
      } catch {}
      open(restore);
    } else if (event?.persisted && dialog.open) choose(kind);
  }
  window.addEventListener("pageshow", restoreGallery);
  let confirmation, feedbackTimer;
  function removeRow(row) {
    if (preview?.row === row) preview.viewer.close();
    if (confirmation?.dataset.id === row.dataset.id) confirmation.close();
    const thumb = row.querySelector(".gallery-thumb");
    if (thumb) { thumbs.unobserve(thumb); unloadThumb(thumb); }
    const entry = row.closest(".gallery-row") || row;
    const section = entry.parentElement;
    entry.remove();
    if (preview?.row !== row) preview?.updateNav?.();
    if (section.childElementCount === 1) section.remove();
    empty();
  }

  function ask(row, hide) {
    if (confirmation || !groups.contains(row) || denied) return;
    const sheet = confirmation = node("dialog","gallery-confirm");
    sheet.dataset.id = row.dataset.id;
    sheet.setAttribute("aria-labelledby","gallery-action-title");
    sheet.setAttribute("aria-describedby","gallery-action-note");
    const symbol = node("span","gallery-symbol");
    symbol.append(icon(hide ? "hidden" : "restore"));
    const title = node("h3","", hide ? t("Приховати з галереї?","Hide from gallery?") :
      t("Повернути до галереї?","Restore to gallery?"));
    title.id = "gallery-action-title";
    const copy = node("p","",hide ?
      t("Лише у твоїй галереї. У чаті вкладення залишиться. Повернути його можна з вкладки «Приховані».",
        "This only changes your gallery. The message stays in the chat. You can restore it from Hidden.") :
      t("Вкладення знову з’явиться у твоїй галереї.","This attachment will reappear in your gallery."));
    copy.id = "gallery-action-note";
    const actions = node("div","gallery-confirm-buttons");
    const cancel = node("button","gallery-cancel",t("Скасувати","Cancel"));
    const accept = node("button","gallery-accept",hide ? t("Приховати","Hide") : t("Повернути","Restore"));
    const error = node("p","gallery-error");
    error.setAttribute("role","alert");
    actions.append(cancel,accept);
    sheet.append(symbol,title,copy,error,actions);
    document.body.append(sheet);
    let saving;
    cancel.onclick = () => sheet.close();
    sheet.oncancel = e => { if (saving) e.preventDefault(); };
    sheet.onclose = () => {
      saving?.abort();
      if (confirmation === sheet) confirmation = null;
      sheet.remove();
    };
    accept.onclick = async () => {
      if (saving || !groups.contains(row)) return;
      saving = new AbortController();
      const timer = setTimeout(() => saving?.abort(),9000);
      accept.disabled = cancel.disabled = true;
      sheet.setAttribute("aria-busy","true");
      error.textContent = "";
      try {
        const changed = await postJson(thread + "/media",{id:Number(row.dataset.id),hidden:hide},saving.signal);
        if (!sheet.open || !groups.contains(row)) return;
        if (!changed.ok || changed.hidden !== hide) throw new Error();
        removeRow(row);
        feedback.replaceChildren(icon("check"),document.createTextNode(hide ?
          t("Переміщено у «Приховані»","Moved to Hidden") : t("Повернуто в галерею","Restored to gallery")));
        clearTimeout(feedbackTimer);
        feedbackTimer = setTimeout(() => feedback.replaceChildren(),2400);
        tablist.querySelector('[aria-selected="true"]').focus({preventScroll:true});
      } catch (err) {
        if (!sheet.open) return;
        if (err.status === 401 || err.status === 403) box.dispatchEvent(new Event("chatdenied"));
        else if (err.status === 404 && groups.contains(row)) removeRow(row);
        else error.textContent = t("Не вдалося зберегти. Спробуй ще раз.","Couldn’t save. Please try again.");
      } finally {
        clearTimeout(timer);
        saving = null;
        accept.disabled = cancel.disabled = false;
        sheet.removeAttribute("aria-busy");
      }
    };
    sheet.showModal();
  }
  function deleted(item) {
    if (!dialog.open || !item?.deleted || !Number.isSafeInteger(item.id)) return;
    if (request) removed.add(item.id);
    const row = groups.querySelector('[data-id="' + item.id + '"]');
    if (row) removeRow(row);
  }
  box.addEventListener("messagechange",e => deleted(e.detail));
  box.addEventListener("chatupdate",e => e.detail?.changes?.forEach(deleted));
  function denyGallery() {
    denied = true;
    clear();
    dialog.close();
    launch.remove();
  }
  box.addEventListener("chatdenied", denyGallery);
  document.addEventListener("orysa:chat-locked", denyGallery);
  // On a fresh Back navigation the deferred script already has the thread
  // and its history entry. Do not wait for unrelated images behind the dialog.
  // The pageshow handler above also covers the browser's back/forward cache.
  restoreGallery();
})();
