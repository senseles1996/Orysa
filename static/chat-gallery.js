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
    files: [t("Файли","Files"),t("Тут з’являться файли з цієї розмови.","Files shared in this chat will appear here.")]
  };
  const glyphs = {
    photos:"M6 3h12q3 0 3 3v12q0 3-3 3H6q-3 0-3-3V6q0-3 3-3Zm-3 13 5-5 6 6 3-3 4 4M16 7a1.4 1.4 0 1 1 0 2.8A1.4 1.4 0 0 1 16 7Z",
    video:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0Zm-11-4 6 4-6 4Z",
    voice:"M3 10v4m4.5-7v10M12 3v18m4.5-14v10M21 10v4",
    files:"M7 3h7l5 5v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm6 0v6h6m-10 4h6m-6 4h4",
    close:"m6 6 12 12M6 18 18 6", next:"m9 6 6 6-6 6"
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
  panel.append(groups,status,more);
  dialog.append(heading,tablist,panel);
  document.body.append(dialog);

  const month = new Intl.DateTimeFormat(locale,{month:"long",year:"numeric"});
  const day = new Intl.DateTimeFormat(locale,{day:"numeric",month:"long",year:"numeric"});
  const clock = new Intl.DateTimeFormat(locale,{hour:"2-digit",minute:"2-digit"});
  const size = new Intl.NumberFormat(locale,{maximumFractionDigits:1});
  let kind, request, next, pages, denied = false;
  // A deletion can arrive via chat polling while an older media response is in flight.
  const removed = new Set();
  function render(item) {
    if (!Number.isSafeInteger(item.id) || item.id <= 0 || item.kind !== kind || removed.has(item.id)) return;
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
    const sender = item.mine ? t("Ви","You") : person;
    const detail = [sender, clock.format(date)];
    let name = item.name;
    if (kind === "photos") {
      const img = node("img","");
      img.loading = "lazy";
      img.decoding = "async";
      img.alt = "";
      img.onerror = () => img.replaceWith(icon("photos"));
      img.src = "/attach/" + item.id;
      link.append(img);
      name ||= t("Фото","Photo");
    } else {
      const badge = node("span","gallery-badge");
      badge.append(icon(kind));
      if (kind === "files") {
        name ||= t("Файл","File");
        if (item.bytes > 0) detail.push(item.bytes >= 1048576
          ? size.format(item.bytes / 1048576) + t(" МБ"," MB")
          : Math.ceil(item.bytes / 1024) + t(" КБ"," KB"));
      } else {
        name = kind === "video" ? t("Відеоповідомлення","Video message") : t("Голосове повідомлення","Voice message");
        if (item.seconds > 0) detail.push(Math.floor(item.seconds / 60) + ":" + String(item.seconds % 60).padStart(2,"0"));
      }
      const copy = node("span","gallery-copy");
      const filename = node("strong","",name);
      filename.dir = "auto";
      copy.append(filename,node("small","",detail.join(" · ")));
      link.append(badge,copy,icon("next"));
    }
    link.setAttribute("aria-label",[t("До повідомлення","Go to message"),name,day.format(date),...detail].join(" · "));
    section.append(link);
  }
  function empty() {
    if (!groups.childElementCount && !next) status.replaceChildren(icon(kind),node("span","",tabs[kind][1]));
  }

  async function load(restore) {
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
      if (response.redirected || [401,403].includes(response.status)) {
        box.dispatchEvent(new Event("chatdenied"));
        return;
      }
      if (!response.ok) throw new Error();
      const data = await response.json();
      if (current !== request) return;
      for (const item of data.items) render(item);
      pages++;
      next = Number.isSafeInteger(data.next) && data.next > 0 ? data.next : null;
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
    if (restore) {
      if (next && pages < restore.pages) return load(restore);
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
    request?.abort();
    request = null;
    kind = key;
    next = null;
    pages = 0;
    for (const tab of tablist.children) {
      const selected = tab.dataset.kind === kind;
      tab.setAttribute("aria-selected",String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
    panel.setAttribute("aria-labelledby","gallery-" + kind);
    panel.dataset.active = kind;
    groups.replaceChildren();
    more.hidden = true;
    panel.scrollTop = 0;
    load(restore);
  }
  for (const [key,[label]] of Object.entries(tabs)) {
    const tab = node("button","gallery-tab",label);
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
  function open(restore) {
    if (denied) return;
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
    removed.clear();
    groups.replaceChildren();
    status.replaceChildren();
  }
  dialog.onclose = () => {
    clear();
    document.querySelector(".chat-more")?.focus({preventScroll:true});
    box.dispatchEvent(new Event("galleryclosed"));
  };
  // Keep only numeric position and tab, never filenames or media responses.
  groups.addEventListener("click",e => {
    const row = e.target.closest(".gallery-item");
    if (!row || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || e.button) return;
    const chatGallery = {kind,pages,scroll:panel.scrollTop,id:Number(row.dataset.id)};
    try {
      const url = new URL(location.href);
      url.searchParams.set("gallery","1");
      history.replaceState({...history.state,chatGallery},"",url);
    } catch {}
  });
  window.addEventListener("pagehide",clear);
  window.addEventListener("pageshow",() => {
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
    } else if (dialog.open) choose(kind);
  });
  function deleted(item) {
    if (!dialog.open || !item?.deleted || !Number.isSafeInteger(item.id)) return;
    if (request) removed.add(item.id);
    const row = groups.querySelector('[data-id="' + item.id + '"]');
    if (!row) return;
    const section = row.parentElement;
    row.remove();
    if (section.childElementCount === 1) section.remove();
    empty();
  }
  box.addEventListener("messagechange",e => deleted(e.detail));
  box.addEventListener("chatupdate",e => e.detail?.changes?.forEach(deleted));
  box.addEventListener("chatdenied",() => {
    denied = true;
    clear();
    dialog.close();
    launch.remove();
  });
})();
