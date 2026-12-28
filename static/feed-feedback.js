// Personal, explicit exclusions apply only to For You. The server is the
// source of truth on reload. Keep no copy of content or IDs in Web Storage.
(() => {
  const tab = document.querySelector('main > .home-filters a[href="/?feed=foryou"][aria-current]');
  const main = tab?.closest("main");
  if (!main || !window.HTMLDialogElement || !document.querySelector('meta[name="csrf-token"]')) return;
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const hiddenAuthors = new Set(), hiddenPosts = new Set();
  const authorUndo = new Map();
  function revealFocus(control) {
    if (!control?.isConnected) return;
    control.focus({preventScroll:true});
    control.scrollIntoView({block:"nearest",behavior:"instant"});
  }
  // Native disabled/inert removes the focused control during a request.
  // Preserve focus and announce the disabled state; click handlers enforce it.
  function pending(control, busy) {
    if (busy) control.setAttribute("aria-disabled", "true");
    else control.removeAttribute("aria-disabled");
  }
  const author = post => post.querySelector(".post-head .author-name")?.getAttribute("href");
  function add(parent, tag, cls, text) {
    const el = document.createElement(tag);
    el.className = cls;
    if (tag === "button") el.type = "button";
    if (text) el.textContent = text;
    parent.append(el);
    return el;
  }
  function sync(post) {
    const hide = hiddenPosts.has(post.id) || hiddenAuthors.has(author(post));
    if (hide) post.querySelectorAll("video,audio").forEach(media => media.pause());
    post.toggleAttribute("data-feed-hidden", hide);
  }
  function change(post, path, scope, hide) {
    return postJson(path, {scope, hidden:hide}, AbortSignal.timeout(10000)).then(() => {
      if (!main.isConnected) return;
      const byAuthor = scope === "author";
      const key = byAuthor ? author(post) : post.id;
      const filter = byAuthor ? hiddenAuthors : hiddenPosts;
      if (hide) filter.add(key);
      else filter.delete(key);
      if (byAuthor) main.querySelectorAll(":scope > article.post").forEach(sync);
      else sync(post);
    });
  }

  function restoreRow(post, path, scope, username, trigger) {
    const note = document.createElement("aside");
    note.className = "feed-undo";
    const text = add(note, "span", "", scope === "post" ?
      t("Допис приховано з «Для вас»", "Post hidden from For You") :
      t("Дописи " + username + " приховано", "Posts by " + username + " hidden"));
    text.setAttribute("role", "status");
    const undo = add(note, "button", "", t("Скасувати", "Undo"));
    undo.setAttribute("aria-label", scope === "post" ?
      t("Скасувати приховування допису", "Undo hiding post") :
      t("Скасувати приховування дописів " + username, "Undo hiding posts by " + username));
    if (scope === "author") authorUndo.set(author(post), undo);
    post.before(note);
    revealFocus(undo);
    undo.onclick = async () => {
      if (undo.getAttribute("aria-disabled") === "true") return;
      pending(undo, true);
      text.textContent = t("Повертаємо…", "Restoring…");
      try {
        await change(post, path, scope, false);
        const ownFocus = note.contains(document.activeElement) || document.activeElement === document.body;
        note.remove();
        if (scope === "author") authorUndo.delete(author(post));
        if (!ownFocus) return;
        // Undoing a post exclusion may leave the author exclusion active.
        // Hand focus to that remaining Undo rather than the invisible card.
        if (!post.hasAttribute("data-feed-hidden")) revealFocus(trigger);
        else revealFocus(authorUndo.get(author(post)) || tab);
      } catch {
        text.textContent = t("Не вдалося повернути допис", "Could not restore the post");
        pending(undo, false);
      }
    };
  }

  function connect(post) {
    if (!post.matches?.("article.post")) return;
    const head = post.querySelector(":scope > .post-head");
    const why = post.querySelector(":scope > .why");
    const own = head?.querySelector(".feed-owner > div");
    if (own && why) own.prepend(why);
    const old = post.querySelector('form[action$="/show-less"]');
    const url = author(post);
    if (!old || !head || !url) return;
    const username = "@" + url.split("/").pop();
    const path = old.getAttribute("action");
    const trigger = add(head, "button", "feed-options", "•••");
    trigger.setAttribute("aria-haspopup", "dialog");
    trigger.setAttribute("aria-label", t("Дії з дописом ", "Post options for ") + username);
    // Replace the ambiguous, author-wide legacy action in the share menu.
    old.remove();
    why?.remove();
    sync(post);
    trigger.onclick = () => {
      const dialog = add(document.body, "dialog", "feed-feedback");
      const label = t("Добірка «Для вас»", "Your For You feed");
      dialog.setAttribute("aria-label", label);
      const bar = add(dialog, "div", "ff-top");
      add(bar, "strong", "", label);
      const close = add(bar, "button", "ff-close", "×");
      close.setAttribute("aria-label", t("Закрити", "Close"));
      close.onclick = () => { if (!busy) dialog.close(); };
      add(dialog, "p", "", t("Підписки та збережені дописи залишаться.", "Your follows and saved posts stay unchanged."));
      const controls = add(dialog, "div", "ff-actions");
      const status = add(dialog, "div", "ff-status");
      status.setAttribute("role", "status");
      let busy = false;
      function setBusy(value) {
        busy = value;
        [close, ...controls.querySelectorAll("button")].forEach(control => pending(control, value));
      }
      for (const scope of ["post", "author"]) {
        const single = scope === "post";
        const action = add(controls, "button", "ff-" + scope);
        const mark = add(action, "span", "ff-icon");
        mark.setAttribute("aria-hidden", "true");
        mark.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' +
          (single ? '<rect x="3" y="4" width="18" height="16" rx="5"/><path d="M8 12h8"/>' :
            '<circle cx="9.5" cy="8" r="4"/><path d="M2 20a7.5 7.5 0 0 1 13.5-4.5M16 19h6"/>') + '</svg>';
        add(action, "span", "", single ? t("Приховати цей допис", "Hide this post") :
          t("Приховати дописи " + username, "Hide posts by " + username));
        action.onclick = async () => {
          if (busy) return;
          setBusy(true);
          status.textContent = t("Зберігаємо…", "Saving…");
          try {
            await change(post, path, scope, true);
            dialog.close();
            if (post.isConnected) restoreRow(post, path, scope, username, trigger);
          } catch {
            setBusy(false);
            status.textContent = t("Не вдалося зберегти. Спробуй знову.", "Could not save. Please try again.");
          }
        };
      }
      if (why) {
        why.open = false;
        dialog.append(why);
      }
      dialog.oncancel = event => { if (busy) event.preventDefault(); };
      dialog.onclose = () => dialog.remove();
      dialog.showModal();
    };
  }
  main.querySelectorAll(":scope > article.post").forEach(connect);
  new MutationObserver(records => {
    for (const {addedNodes} of records) for (const node of addedNodes) connect(node);
  }).observe(main, {childList:true});
})();
