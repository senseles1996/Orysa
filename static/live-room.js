// Progressive enhancement for the existing server-rendered avatar broadcast.
(() => {
  const stage = document.querySelector(".live-room");
  const panel = stage?.nextElementSibling;
  const chat = panel?.querySelector(".live-chat");
  const host = stage?.querySelector('a[href^="/profile/"]');
  if (!host || !chat) return;
  const uk = document.documentElement.lang === "uk";
  const tr = (a, b) => uk ? a : b;
  const username = host.pathname.split("/").pop();
  const form = panel.querySelector("form.comment-form");
  const report = panel.querySelector(".post-menu");
  const main = stage.parentElement;
  const title = main.querySelector("h1");
  const ai = main.querySelector(".ai-label");
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text) node.textContent = text;
    return node;
  };
  const icons = {
    chat:"M21 11a9 9 0 0 1-13 8l-5 2 1.5-5A9 9 0 1 1 21 11Z",
    exit:"M6 6l12 12M6 18L18 6",
    report:"M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM12 7v5m0 4v.1",
    send:"M12 20V4m-7 7 7-7 7 7",
    gift:"M3 8h18v4H3zM5 12v9h14v-9M12 8v13M12 8C2 8 5 0 9 3q2 1 3 5C22 8 19 0 15 3q-2 1-3 5",
    share:"M12 15V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2"
  };
  function icon(node, key, label) {
    node.setAttribute("aria-label", label);
    node.title = label;
    node.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + icons[key] + '"/></svg>';
    return node;
  }
  function button(cls, text, fn) {
    const b = el("button", cls, text);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  }
  function sheet(name) {
    const dialog = el("dialog", "broadcast-sheet");
    dialog.setAttribute("aria-label", name);
    const head = el("header", "sheet-head");
    head.append(el("h2", "", name), icon(button("broadcast-icon", "", () => dialog.close()),
      "exit", tr("Закрити", "Close")));
    dialog.append(head);
    dialog.addEventListener("click", e => {
      if (e.target === dialog && e.clientY < dialog.getBoundingClientRect().top) dialog.close();
    });
    document.body.append(dialog);
    return dialog;
  }
  const head = el("div", "broadcast-head");
  const byline = el("div", "broadcast-host");
  host.textContent = host.textContent.trim();
  byline.append(host, title);
  const badge = el("span", "broadcast-badge", "LIVE");
  const exit = icon(el("a", "broadcast-icon"), "exit", tr("До ефірів", "Back to live"));
  exit.href = "/live";
  head.append(badge, byline);
  if (report) {
    const name = report.querySelector("summary").textContent.trim();
    const dialog = sheet(name);
    dialog.append(report.querySelector("form"));
    report.remove();
    head.append(icon(button("broadcast-icon", "", () => dialog.showModal()), "report", name));
  }
  const toggle = icon(button("broadcast-icon", "", () => {
    chat.hidden = !chat.hidden;
    toggle.setAttribute("aria-expanded", String(!chat.hidden));
    const label = chat.hidden ? tr("Показати чат", "Show chat") : tr("Сховати чат", "Hide chat");
    toggle.setAttribute("aria-label", label);
    toggle.title = label;
    if (!chat.hidden) latest();
    jump.hidden = true;
  }), "chat", tr("Сховати чат", "Hide chat"));
  chat.id = "broadcast-chat";
  toggle.setAttribute("aria-controls", chat.id);
  toggle.setAttribute("aria-expanded", "true");
  head.append(toggle, exit);

  // Only the host receives a chat form without a report menu.
  if (form && !report) {
    const name = tr("Вийти з ефіру?", "Leave live?");
    const leave = sheet(name);
    const back = el("a", "btn btn-secondary", tr("Вийти й залишити ефір активним", "Leave and keep streaming"));
    back.href = exit.pathname;
    const error = el("p", "gift-info");
    error.setAttribute("role", "alert");
    const end = button("btn btn-primary", tr("Завершити для всіх", "End for everyone"), async () => {
      if (end.disabled) return;
      end.disabled = true;
      error.textContent = "";
      try {
        // /live/stop targets the current session. Reject an obsolete open tab.
        const page = await readPage(location.pathname);
        if (page.querySelector(".comment-form")?.getAttribute("action") !== form.getAttribute("action")
            || page.querySelector(".live-room + section .post-menu")) {
          location.reload();
          return;
        }
        if (!leave.open) return;
        const result = await postJson("/live/stop", {});
        if (!result.ok || result.live !== false) throw new Error(T.requestError);
        stopped = true;
        pause();
        location.replace("/live");
      } catch (e) {
        error.textContent = e.message;
        end.disabled = false;
      }
    });
    leave.classList.add("broadcast-leave");
    leave.append(back, end, error);
    exit.setAttribute("aria-label", name);
    exit.title = name;
    exit.addEventListener("click", e => {
      e.preventDefault();
      leave.showModal();
    });
  }
  main.prepend(head);
  stage.querySelector("p.muted").remove();
  const actions = el("div", "broadcast-actions");
  const status = el("div", "broadcast-status");
  status.setAttribute("role", "status");
  const giftLink = panel.querySelector('a[href^="/profile/"]');
  giftLink?.parentElement.remove();
  if (form) {
    form.classList.remove("comment-form");
    const input = form.elements.body;
    input.placeholder = tr("Напиши щось…", "Say something…");
    form.querySelector("button").className = "broadcast-icon";
    icon(form.querySelector("button"), "send", tr("Надіслати", "Send"));
    actions.append(form);
  } else {
    const login = el("a", "broadcast-login", tr("Увійти в чат", "Sign in to chat"));
    login.href = "/login";
    actions.append(login);
  }
  panel.append(status, actions);
  stage.classList.remove("card");
  panel.classList.remove("card");
  document.body.classList.add("broadcast");
  // Mobile keyboards can shrink the visual viewport without resizing 100dvh.
  const viewport = window.visualViewport;
  function fitKeyboard() {
    const covered = viewport.scale === 1
      ? Math.max(0, innerHeight - viewport.height - viewport.offsetTop) : 0;
    document.body.style.setProperty("--live-keyboard", covered + "px");
  }
  viewport?.addEventListener("resize", fitKeyboard);
  viewport?.addEventListener("scroll", fitKeyboard);
  if (viewport) fitKeyboard();
  chat.tabIndex = 0;
  chat.setAttribute("aria-label", tr("Чат ефіру", "Live chat"));
  const jump = button("broadcast-jump", tr("Нові повідомлення ↓", "New messages ↓"), () => {
    latest();
    chat.focus({preventScroll:true});
  });
  jump.hidden = true;
  chat.after(jump);
  function latest() {
    chat.scrollTop = chat.scrollHeight;
    jump.hidden = true;
  }
  function nearBottom() {
    return chat.scrollHeight - chat.scrollTop - chat.clientHeight < 40;
  }
  chat.addEventListener("scroll", () => { if (nearBottom()) jump.hidden = true; });
  latest();
  function notify(text) {
    status.textContent = text;
    clearTimeout(notify.timer);
    notify.timer = setTimeout(() => { status.textContent = ""; }, 4500);
  }
  const share = button("broadcast-icon", "", async () => {
    try {
      if (navigator.share) await navigator.share({title:document.title, url:location.href});
      else {
        await navigator.clipboard.writeText(location.href);
        notify(tr("Посилання скопійовано", "Link copied"));
      }
    } catch (error) {
      if (error.name !== "AbortError") notify(tr("Не вдалося поділитися", "Could not share"));
    }
  });
  actions.append(icon(share, "share", tr("Поділитися", "Share")));

  // No dedicated chat read endpoint. Read only this room's authorised HTML.
  async function readPage(path, signal) {
    const response = await fetch(path, {cache:"no-store", signal, redirect:"error"});
    if (!response.ok) throw Object.assign(new Error(T.requestError), {status:response.status});
    return new DOMParser().parseFromString(await response.text(), "text/html");
  }
  let timer, pending, stopped = false;
  function pause() {
    clearTimeout(timer);
    pending?.abort();
  }
  async function refresh(sent = false) {
    pause();
    if (document.hidden || stopped) return;
    const request = pending = new AbortController();
    try {
      const page = await readPage(location.pathname, request.signal);
      if (request.signal.aborted) return;
      const fresh = page.querySelector(".live-chat");
      if (!fresh || (form && page.querySelector(".comment-form")?.getAttribute("action") !== form.getAttribute("action"))) {
        stopped = true;
        location.reload();
        return;
      }
      if (fresh.innerHTML !== chat.innerHTML) {
        const follow = sent || nearBottom();
        chat.replaceChildren(...fresh.childNodes);
        if (follow) latest();
        else if (!chat.hidden) jump.hidden = false;
      }
    } catch (error) {
      if (request.signal.aborted) return;
      if ([401,403,404].includes(error.status)) {
        stopped = true;
        location.reload();
        return;
      }
      if (sent) notify(tr("Надіслано. Оновлюємо чат…", "Sent. Refreshing chat…"));
    } finally {
      if (!request.signal.aborted && !stopped) timer = setTimeout(refresh, 6000);
    }
  }
  form?.addEventListener("submit", async event => {
    event.preventDefault();
    const input = form.elements.body;
    const body = input.value.trim();
    if (!body || form.dataset.busy) return;
    form.dataset.busy = "1";
    try {
      const response = await postJson(form.getAttribute("action"), {body});
      if (!response.ok) throw new Error(T.requestError);
      if (input.value.trim() === body) input.value = "";
      if (chat.hidden) toggle.click();
      refresh(true);
    } catch (error) { notify(error.message); }
    finally { delete form.dataset.busy; }
  });
  timer = setTimeout(refresh, 6000);
  document.addEventListener("visibilitychange", () => document.hidden ? pause() : refresh());
  window.addEventListener("pagehide", pause);
  window.addEventListener("pageshow", e => { if (e.persisted) refresh(); });

  // Only other signed-in viewers of a human host have a report form.
  if (!form || !report || ai || !giftLink) return;
  const gifts = sheet(tr("Подарунки", "Gifts") + " · @" + username);
  const tabs = el("div", "gift-tabs");
  const grid = el("div", "gift-grid");
  const info = el("p", "gift-info");
  info.setAttribute("role", "status");
  const confirm = el("div", "gift-review");
  const send = button("btn btn-primary", tr("Підтвердити", "Confirm"), deliver);
  const note = el("input", "");
  note.type = "text";
  note.maxLength = 200;
  note.placeholder = tr("Повідомлення за бажанням", "Optional message");
  note.setAttribute("aria-label", note.placeholder);
  const summary = el("p", "");
  const review = el("div", "gift-overview");
  const preview = el("div", "gift-sample");
  const replay = button("gift-replay", tr("Переглянути ще раз", "Replay preview"), previewChoice);
  const details = el("div", "");
  summary.setAttribute("aria-live", "polite");
  details.append(summary, replay);
  review.append(preview, details);
  confirm.append(review, note, send);
  confirm.hidden = true;
  const budget = el("select", "gift-budget");
  budget.setAttribute("aria-label", tr("Ціна подарунка", "Gift price"));
  budget.add(new Option(tr("Усі ціни", "All prices"), "all"));
  const affordable = new Option(tr("За балансом", "Within balance"), "balance");
  budget.add(affordable);
  for (const cap of [50, 250, 1000]) budget.add(new Option(tr("До ", "Up to ") + cap + " ◈", String(cap)));
  let balance = null;
  const toolbar = el("div", "gift-tools");
  toolbar.append(info, budget);
  const empty = el("p", "gift-info");
  empty.setAttribute("role", "status");
  gifts.append(tabs, toolbar, empty, grid, confirm);
  budget.addEventListener("change", () => {
    const cap = budget.value === "balance" ? balance : Number(budget.value);
    let count = 0;
    for (const tile of grid.children) {
      tile.hidden = budget.value !== "all" && Number(tile.dataset.price) > cap;
      if (!tile.hidden) count++;
      else if (tile.getAttribute("aria-pressed") === "true") {
        tile.setAttribute("aria-pressed", "false");
        selected = null;
        confirm.hidden = true;
      }
    }
    empty.textContent = count ? "" : tr("За цю суму подарунків немає", "No gifts in this price range");
    grid.scrollTop = 0;
  });
  const animateTab = button("", tr("Анімації", "Animations"), () => load(false));
  const wardrobeTab = button("", tr("Гардероб", "Wardrobe"), () => load(true));
  tabs.append(animateTab, wardrobeTab);
  const open = button("broadcast-icon broadcast-gift", "", () => {
    gifts.showModal();
    if (!sending) load(false);
  });
  actions.insertBefore(icon(open, "gift", tr("Подарунки", "Gifts")), share);
  let loading, selected, sending = false;
  gifts.addEventListener("close", () => { loading?.abort(); if (!sending) note.value = ""; });
  function artwork(item) {
    const art = el("span", "gift-art");
    art.setAttribute("aria-hidden", "true");
    if (item.value) addGarmentPicture(art, item.value);
    if (!art.children.length) art.textContent = item.emoji || "🎁";
    return art;
  }
  function previewChoice() {
    if (selected) preview.replaceChildren(artwork(selected));
  }
  function showEffect(item) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const effect = el("div", "live-effect");
    effect.setAttribute("aria-hidden", "true");
    effect.append(artwork(item));
    stage.append(effect);
    effect.addEventListener("animationend", e => { if (e.target === effect) effect.remove(); });
    setTimeout(() => effect.remove(), 3000);
  }
  function addChoice(item) {
    const tile = button("gift-tile", "", () => {
      if (sending) return;
      selected = item;
      for (const other of grid.children) other.setAttribute("aria-pressed", String(other === tile));
      summary.textContent = item.value
        ? tr("«" + item.label + "» перейде з твого гардероба до @", "Transfer “" + item.label + "” from your wardrobe to @") + username
        : item.description + " → @" + username;
      send.textContent = item.price ? tr("Списати " + item.price + " ◈ і подарувати", "Spend " + item.price + " ◈ and send")
        : tr("Передати річ", "Transfer item");
      send.disabled = balance !== null && Number(item.price) > balance;
      if (send.disabled) send.textContent = tr("Бракує ", "Short by ") + (Number(item.price) - balance) + " ◈";
      previewChoice();
      confirm.hidden = false;
      tile.scrollIntoView({block:"nearest"});
      confirm.scrollIntoView({block:"nearest"});
    });
    tile.setAttribute("aria-pressed", "false");
    if (item.value) addGarmentPicture(tile, item.value);
    if (!tile.children.length) tile.append(el("span", "gift-symbol", item.emoji));
    tile.append(el("span", "", item.label));
    if (item.price) tile.dataset.price = item.price;
    if (item.price) tile.append(el("small", "", item.price + " ◈"));
    grid.append(tile);
  }
  async function load(wardrobe) {
    if (sending) return;
    loading?.abort();
    const request = loading = new AbortController();
    selected = null;
    balance = null;
    send.disabled = false;
    budget.hidden = true;
    budget.value = "all";
    empty.textContent = "";
    grid.replaceChildren();
    confirm.hidden = true;
    info.textContent = tr("Завантаження…", "Loading…");
    animateTab.setAttribute("aria-pressed", String(!wardrobe));
    wardrobeTab.setAttribute("aria-pressed", String(wardrobe));
    try {
      const doc = await readPage(wardrobe ? "/collections" : host.pathname, request.signal);
      if (request.signal.aborted) return;
      if (wardrobe) {
        for (const source of doc.querySelectorAll('form[action="/gifts"]')) {
          const {field, value, idem} = source.elements;
          if (!["top","bottoms","shoes","accessory"].includes(field.value)) continue;
          const label = source.closest(".item-card").querySelector("strong").textContent;
          addChoice({label, value:value.value, emoji:"🎁",
            url:"/gifts", data:{username, field:field.value, value:value.value, idem:idem.value}});
        }
        info.textContent = grid.children.length ? tr("Передача власної речі", "Transfer an item you own")
          : tr("Немає речей для передачі", "No items available to transfer");
      } else {
        const path = "/users/" + username + "/gift";
        const source = doc.querySelector('form[action="' + path + '"]');
        if (!source) throw new Error(T.requestError);
        for (const option of source.elements.gift_key.options) {
          const description = option.textContent.trim();
          const match = description.match(/^(\S+) (.+) — (\d+)/);
          if (!match) continue;
          addChoice({label:match[2], emoji:match[1], price:match[3], description,
            url:path, data:{gift_key:option.value, idem:source.elements.idem.value}});
        }
        if (!grid.children.length) throw new Error(T.requestError);
        const label = source.querySelector(".coin-inline")?.nextSibling?.textContent.trim().replace(/[)]$/, "");
        if (/^\d+$/.test(label)) balance = Number(label);
        affordable.disabled = balance === null;
        info.textContent = balance === null ? "" : tr("Баланс ", "Balance ") + balance + " ◈";
        budget.hidden = false;
      }
    } catch {
      if (request.signal.aborted) return;
      info.textContent = tr("Не вдалося завантажити. ", "Could not load. ");
      info.append(button("gift-retry", T.itemRetry, () => load(wardrobe)));
    }
  }
  async function deliver() {
    if (!selected || sending) return;
    const item = selected;
    sending = budget.disabled = send.disabled = animateTab.disabled = wardrobeTab.disabled = true;
    try {
      const data = await postJson(item.url, {...item.data, message:note.value.trim()});
      if (!data.ok) throw new Error(T.requestError);
      gifts.close();
      note.value = "";
      if (!data.replay) showEffect(item);
      notify(data.replay ? tr("Запит уже виконано", "Already processed") : tr("Подарунок надіслано", "Gift sent"));
    } catch (error) {
      if (gifts.open) info.textContent = error.message;
      else notify(error.message);
    } finally {
      sending = budget.disabled = send.disabled = animateTab.disabled = wardrobeTab.disabled = false;
    }
  }
})();
