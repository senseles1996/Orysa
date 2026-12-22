// A tap on a named friend creates one invitation in their existing conversation.
// The picker never loads the external player or private message history.
(() => {
  "use strict";
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const signedIn = !!document.querySelector('meta[name="csrf-token"]');
  const label = t("Дивитися разом", "Watch together");
  const icon = '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="7.5" r="3.25"/><path d="M2 20v-1a6 6 0 0 1 9.5-4.9M15 4.5a3.25 3.25 0 0 1 0 6.2M15 14l6 3.5-6 3.5z"/></svg>';
  function add(parent, tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (tag === "button") node.type = "button";
    if (text) node.textContent = text;
    parent.append(node);
    return node;
  }

  window.orysaWatchTogether = function (item) {
    if (!signedIn) {
      location.assign("/login");
      return false;
    }
    if (!window.HTMLDialogElement || document.querySelector(".watch-friends[open]")) return false;
    const sheet = add(document.body,"dialog","watch-friends");
    sheet.setAttribute("aria-label",label);
    const top = add(sheet,"header","wf-header");
    add(top,"span","wf-icon").innerHTML = icon;
    const heading = add(top,"div","wf-heading");
    add(heading,"strong","",label);
    add(heading,"div","wf-title",item.title || t("Відео Orysa", "Orysa video"));
    const close = add(top,"button","wf-close","×");
    close.setAttribute("aria-label",t("Закрити","Close"));
    close.autofocus = true;
    close.onclick = () => sheet.close();
    add(sheet,"p","wf-help",t("Торкнися імені, щоб надіслати запрошення в чат.",
      "Tap a name to send an invitation in chat."));
    const search = add(sheet,"input","wf-search");
    search.type = "search";
    search.maxLength = 50;
    search.autocomplete = "off";
    search.placeholder = t("Знайти серед друзів","Search friends");
    search.setAttribute("aria-label",search.placeholder);
    const note = add(sheet,"div","wf-note");
    note.setAttribute("role","status");
    const list = add(sheet,"div","wf-list");
    const keys = new Map();
    let busy = false, seq = 0, timer;
    sheet.oncancel = event => { if (busy) event.preventDefault(); };
    sheet.onclose = () => { clearTimeout(timer); seq++; sheet.remove(); };
    sheet.showModal();

    function wait(active) {
      busy = close.disabled = search.disabled = active;
      for (const btn of list.children) btn.disabled = active;
      sheet.setAttribute("aria-busy", String(active));
    }
    async function invite(peer) {
      if (busy) return;
      clearTimeout(timer);
      seq++;
      wait(true);
      const path = "/messages/" + encodeURIComponent(peer);
      if (!keys.has(peer)) keys.set(peer, newMessageId());
      note.textContent = t("Надсилаємо запрошення…","Sending invitation…");
      try {
        const source = item.kind === "youtube" ? {kind:"youtube",url:item.url} : {kind:"clip",clip:item.clip};
        const {together} = await postJson(path + "/together", {
          action:"invite", ...source, from_watch:true, client_id:keys.get(peer)
        }, AbortSignal.timeout(12000));
        if (!together?.session) throw new Error();
        try {
          sessionStorage.setItem("orysa:watch:handoff",JSON.stringify({
            peer, session:together.session, id:together.id, at:Date.now()
          }));
        } catch (_) {}
        sheet.close();
        location.assign(path);
      } catch (e) {
        wait(false);
        if (e.status === 409) {
          note.textContent = t("Сеанс уже триває або відео недоступне обом. ",
            "A session is open or this video is unavailable to one of you. ");
          add(note,"a","",t("Відкрити чат","Open chat")).href = path;
        } else {
          note.textContent = t("Не вдалося запросити. Перевір зв’язок і доступ до чату.",
            "Could not invite. Check your connection and chat access.");
        }
      }
    }
    async function load() {
      const ticket = ++seq;
      const term = search.value.trim();
      note.textContent = t("Шукаємо друзів…","Finding friends…");
      try {
        const response = await fetch("/api/watch/friends?q="+encodeURIComponent(term),
          {cache:"no-store",signal:AbortSignal.timeout(9000)});
        if (!response.ok) throw new Error();
        const {friends} = await response.json();
        if (!sheet.open || ticket !== seq) return;
        note.textContent = "";
        if (!friends.length) {
          note.textContent = term ? t("Нікого не знайдено","No matches") :
            t("Тут з’являться взаємні підписки. ", "Mutual followers appear here. ");
          if (!term) add(note,"a","",t("Знайти друзів","Find friends")).href = "/people";
        }
        for (const {username,name,picture} of friends) {
          const btn = add(list,"button","wf-friend");
          btn.setAttribute("aria-label",t("Запросити ","Invite ")+name+" @"+username);
          const avatar = add(btn,"span","wf-avatar",Array.from(name)[0].toUpperCase());
          if (picture) {
            const pic = add(avatar,"img","");
            pic.alt = "";
            pic.loading = "lazy";
            pic.onerror = () => pic.remove();
            pic.src = picture;
          }
          const detail = add(btn,"span","wf-person");
          add(detail,"bdi","",name);
          add(detail,"small","","@"+username);
          add(btn,"span","wf-invite",t("Запросити","Invite"));
          btn.onclick = () => invite(username);
        }
      } catch (_) {
        if (!sheet.open || ticket !== seq) return;
        note.textContent = t("Друзі не завантажились. ","Could not load friends. ");
        add(note,"button","wf-invite",t("Ще раз","Retry")).onclick = load;
      }
    }
    search.oninput = () => {
      clearTimeout(timer);
      seq++;
      list.replaceChildren();
      timer = setTimeout(load,180);
    };
    load();
    return true;
  };

  const feed = document.querySelector(".watch-feed");
  if (!feed || !signedIn) return;
  function connect(slide) {
    const rail = slide.querySelector(".slide-rail");
    const video = slide.querySelector("video");
    if (!rail || !video || rail.querySelector(".watch-together")) return;
    const clip = slide.hasAttribute("data-studio-film") ?
      slide.id.slice("slide-orysa-".length) : "post:"+slide.id.slice(6);
    const btn = add(rail,"button","rail-btn watch-together");
    btn.innerHTML = icon;
    btn.setAttribute("aria-label",label);
    add(btn,"span","",t("Разом","Together"));
    rail.querySelector(".watch-share")?.before(btn);
    btn.onclick = () => {
      if (window.orysaWatchTogether({kind:"clip",clip,title:slide.querySelector(".slide-body")?.textContent.trim()}))
        video.pause();
    };
  }
  feed.querySelectorAll(".slide").forEach(connect);
  new MutationObserver(records => {
    for (const {addedNodes} of records) {
      for (const node of addedNodes) if (node.matches?.(".slide")) connect(node);
    }
  }).observe(feed,{childList:true});
})();
