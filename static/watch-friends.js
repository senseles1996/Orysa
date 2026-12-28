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

  function shareTools(container, clip, lab) {
    const url = location.origin + "/watch?clip=" + clip.slice(5);
    const copy = add(container,"button","wf-copy");
    copy.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.75 1.75M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.75-1.75"/></svg>';
    add(copy,"span","",t("Скопіювати посилання","Copy video link"));
    const status = add(container,"div","wf-note");
    status.setAttribute("role","status");
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(url);
        status.textContent = t("Скопійовано. Посилання відкриває лише публічне відео.",
          "Copied. The link opens only the public video.");
      } catch (_) {
        status.replaceChildren();
        const input = add(status,"input","wf-search");
        input.readOnly = true;
        input.value = url;
        input.setAttribute("aria-label",t("Посилання на відео","Video link"));
        input.select();
      }
    };
    if (!lab) return;
    // The loopback test harness is the only server which issues tickets.
    const issue = add(container,"button","wf-copy","Створити запрошення на 30 хв");
    const revoke = add(container,"button","wf-copy","Відкликати запрошення");
    const output = add(container,"div","wf-note");
    for (const [button,action] of [[issue,"create"],[revoke,"revoke"]]) {
      button.onclick = async () => {
        issue.disabled = revoke.disabled = true;
        output.replaceChildren();
        try {
          const result = await postJson("/api/watch/link",{action,clip},AbortSignal.timeout(9000));
          if (action === "revoke") output.textContent = "Запрошення відкликано";
          else {
            const field = add(output,"input","wf-search");
            field.readOnly = true;
            field.value = url + "#ticket=" + result.token;
            field.setAttribute("aria-label","Тимчасове запрошення");
            field.select();
          }
        } catch (_) { output.textContent = "Дія недоступна"; }
        finally { issue.disabled = revoke.disabled = false; }
      };
    }
  }

  window.orysaWatchTogether = function (item, returnFocus) {
    if (!signedIn) {
      location.assign("/login");
      return false;
    }
    if (!window.HTMLDialogElement || document.querySelector(".watch-friends[open]")) return false;
    const opener = document.activeElement;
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
    const share = add(sheet,"div","wf-share");
    const keys = new Map();
    let busy = false, seq = 0, timer;
    sheet.oncancel = event => { if (busy) event.preventDefault(); };
    sheet.onclose = () => {
      clearTimeout(timer);
      seq++;
      sheet.remove();
      // Native dialog return focus cannot restore a hidden menu item. The
      // caller can provide its still-visible summary instead. Don't steal
      // focus from a new dialog or a control the user has already reached.
      const active = document.activeElement;
      if (returnFocus?.isConnected && returnFocus.getClientRects().length &&
          (active === document.body || active === opener) &&
          !document.querySelector("dialog[open]"))
        returnFocus.focus({preventScroll:true});
    };
    sheet.showModal();

    function wait(active) {
      busy = close.disabled = search.disabled = active;
      for (const btn of list.children) btn.disabled = active;
      share.inert = active;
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
        if (item.ticket) source.watch_link = item.ticket;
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
        const clip = !term && /^post:[1-9][0-9]{0,17}$/.test(item.clip) ? item.clip : "";
        const response = await fetch("/api/watch/friends?q="+encodeURIComponent(term) +
          (clip ? "&clip="+encodeURIComponent(clip) : ""),
          {cache:"no-store",signal:AbortSignal.timeout(9000)});
        if (!response.ok) throw new Error();
        const {friends,shareable,link_lab} = await response.json();
        if (!sheet.open || ticket !== seq) return;
        note.textContent = "";
        if (shareable && clip) shareTools(share,clip,link_lab);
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
      share.replaceChildren();
      timer = setTimeout(load,180);
    };
    if (item.ticket && item.peer) {
      search.hidden = true;
      sheet.querySelector(".wf-help").textContent = "@" + item.peer;
      invite(item.peer);
    } else load();
    return true;
  };

  const card = document.querySelector(".watch-link-card[data-clip]");
  if (card) {
    const clip = "post:" + card.dataset.clip;
    const start = card.querySelector(".wl-start");
    const hint = card.querySelector(".wl-hint");
    const ticket = card.hasAttribute("data-link-lab") &&
      /^#ticket=([A-Za-z0-9_-]{32})$/.exec(location.hash)?.[1];
    if (!signedIn) {
      if (ticket) start.hash += "." + ticket;
      for (const link of document.querySelectorAll('a[href="/login"],a[href="/register"]'))
        link.setAttribute("href",link.pathname + start.hash);
    } else if (ticket) {
      start.disabled = true;
      postJson("/api/watch/link",{action:"check",clip,token:ticket},AbortSignal.timeout(9000))
        .then(({peer}) => {
          if (!peer) {
            start.hidden = true;
            hint.textContent = t("Для перегляду разом потрібна взаємна підписка. Відео можна відкрити окремо.",
              "Watching together requires mutual follows. You can still open the video.");
            return;
          }
          start.textContent = t("Запросити @","Invite @") + peer;
          hint.textContent = t("Запрошення з’явиться у вашому чаті.","The invitation will appear in your chat.");
          start.onclick = () => window.orysaWatchTogether({kind:"clip",clip,ticket,peer});
          start.disabled = false;
        }).catch(() => {
          start.hidden = true;
          hint.textContent = t("Запрошення недоступне. Відео можна відкрити окремо.",
            "This invitation is unavailable. You can still open the video.");
        });
    } else {
      start.onclick = () => window.orysaWatchTogether({kind:"clip",clip});
    }
    return;
  }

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
