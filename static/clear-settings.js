/* Every form is usable in server HTML. Move the original nodes so form state,
   permission prompts and passkey handlers remain attached. */
(() => {
  const main = document.querySelector('main:has(form[action="/settings/privacy"])');
  if (!main) return;
  const uk = document.documentElement.lang === "uk";
  const label = (a, b) => uk ? a : b;
  const list = [
    [label("Обліковий запис", "Account"), ["username", "privacy", "close-friends", "age"]],
    [label("Застосунок", "App"), ["install-app", "appearance", "motion", "sound-identity", "language", "notifications", "push", "interests"]],
    [label("Вхід і безпека", "Sign-in and security"), ["security", "two-factor", "passkeys", "sessions"]],
    [label("Додаткові можливості", "More tools"), ["business", "student", "tokens"]],
    [label("Керування даними", "Manage data"), ["data", "delete"]]
  ];
  const titles = {
    username: label("Ім’я користувача", "Username"),
    security: label("Пошта й пароль", "Email and password"),
    appearance: label("Тема", "Theme"),
    motion: label("Анімації Fluid", "Fluid motion"),
    "two-factor": label("Двоетапний вхід", "Two-step verification"),
    passkeys: label("Ключі доступу", "Passkeys"),
    interests: label("Рекомендації у стрічці", "Feed recommendations"),
    push: label("Сповіщення на пристрої", "Device notifications"),
    notifications: label("Події та нагадування", "Activity and reminders"),
    data: label("Завантажити свої дані", "Download your data"),
    student: label("Студентський статус", "Student badge"),
    delete: label("Видалити акаунт", "Delete account")
  };
  // Match familiar names for visible settings without indexing private form values.
  const aliases = {
    passkeys: ["Face ID", "Touch ID", "PIN", ...label(["біометрія", "відбиток", "відбитком"], ["biometric", "fingerprint"])]
  };
  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const search = make("input", "settings-search");
  search.type = "search";
  search.placeholder = label("Пошук у налаштуваннях", "Find a setting");
  search.setAttribute("aria-label", search.placeholder);
  search.autocomplete = "off";
  const empty = make("p","muted",label("Не знайдено. Спробуйте інше слово.", "No matches. Try another word."));
  empty.setAttribute("role","status");
  empty.hidden = true;
  main.classList.add("clear-settings");
  main.querySelector("h1").after(search, empty);
  const rows = new Map();
  const currentTheme = document.documentElement.dataset.theme;
  for (const [title, keys] of list) {
    const group = make("section", "settings-group");
    group.append(make("h2", "", title));
    for (const key of keys) {
      const panel = document.getElementById(key);
      const heading = panel?.querySelector(":scope > h2");
      if (!heading || panel.parentElement !== main) continue;
      const initial = heading.textContent.trim();
      const name = titles[key] || initial;
      const row = make("details", "setting");
      row.id = key;
      panel.removeAttribute("id");
      const toggle = make("summary", "setting-toggle");
      const glyph = heading.querySelector("svg");
      if (glyph) toggle.append(glyph);
      heading.remove();
      toggle.append(make("span", "setting-name", name));
      let note = panel.dataset.settingNote;
      const terms = [...(aliases[key] || [])];
      if (key === "motion") {
        // The device preference is applied before this row is built.
        for (const option of panel.querySelectorAll('.fluid-motion input[name="orysa-fluid"]')) {
          const caption = option.parentElement.querySelector("span").textContent.trim();
          terms.push(caption);
          if (option.checked) note = caption;
        }
      }
      if (key === "appearance") {
        for (const link of panel.querySelectorAll('a[href^="/theme/"]')) {
          terms.push(link.textContent.trim());
          if (link.pathname === "/theme/" + currentTheme) {
            link.setAttribute("aria-current", "true");
            note = link.textContent.trim();
          }
          link.setAttribute("href", link.pathname + "?" + new URLSearchParams({ next: "/settings#appearance" }));
        }
      }
      if (key === "language") {
        for (const option of panel.querySelectorAll('select[name="language"] option')) {
          terms.push(option.textContent.trim());
        }
      }
      if (key === "privacy") {
        note = panel.dataset.private === "1" ? label("Приватний", "Private") : label("Публічний", "Public");
        const pending = panel.querySelectorAll('form[action^="/users/"][action*="approve"]').length;
        if (pending) note += " · " + pending;
      }
      if (key === "two-factor") note = panel.dataset.enabled === "1"
        ? label("Увімкнено", "On") : label("Вимкнено", "Off");
      if (key === "appearance" && note === name) note = label("Системна", "System");
      if (note && note!==name) toggle.append(make("span", "setting-note", note));
      row.append(toggle, panel);
      rows.set(key, {row, index:[name, initial, note, title, key].join(" ").toLocaleLowerCase(), terms:terms.map(term => term.toLocaleLowerCase())});
      group.append(row);
    }
    if (group.childElementCount > 1) main.append(group);
  }
  // Product information belongs after personal settings, not between the
  // search field and the first account control. Include its links in search.
  const about = main.querySelector("#about-orysa");
  const aboutLinks = [...(about?.querySelectorAll(".about-links a") || [])];
  const aboutTitle = about?.querySelector("h2")?.textContent.trim().toLocaleLowerCase() || "";
  if (about) main.append(about);
  function matchesTerm(term, text) {
    // Additional terms match word prefixes: PIN should not find Filipino.
    for (let at = term.indexOf(text); at >= 0; at = term.indexOf(text, at + 1)) {
      if (at === 0 || /[^\p{L}\p{N}\p{M}]$/u.test(term.slice(0, at))) return true;
    }
    return false;
  }
  function filter() {
    const text = search.value.toLocaleLowerCase().trim();
    for (const {row,index,terms} of rows.values()) row.hidden = !index.includes(text) && !terms.some(term => matchesTerm(term, text));
    const groups = [...main.querySelectorAll(".settings-group")];
    for (const group of groups) group.hidden = !group.querySelector("details:not([hidden])");
    for (const link of aboutLinks) {
      link.hidden = !aboutTitle.includes(text) && !link.textContent.trim().toLocaleLowerCase().includes(text);
    }
    if (about) about.hidden = !aboutLinks.some(link => !link.hidden);
    empty.hidden = groups.some(g => !g.hidden) || !!(about && !about.hidden);
  }
  search.addEventListener("input",filter);
  main.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented) return;
    const panel = event.target.closest("details.setting[open]");
    if (!panel) return;
    panel.open = false;
    panel.querySelector("summary").focus();
  });
  function reveal() {
    const selected = rows.get(location.hash.slice(1))?.row;
    if (!selected) return;
    search.value = "";
    filter();
    selected.open = true;
    const toggle = selected.firstElementChild;
    toggle.focus({preventScroll:true});
    selected.scrollIntoView({block:"start", behavior:"instant"});
    // During initial fragment navigation Chromium may focus the anchor
    // after the deferred script, clearing the summary's focus. Restore it
    // after layout, but never override focus the user moved elsewhere.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (location.hash === "#" + selected.id && selected.open &&
          document.activeElement === document.body) toggle.focus({preventScroll:true});
    }));
  }
  window.addEventListener("hashchange", reveal);
  // Preserve this entry's visual state when visiting a link from Settings.
  // Only queries found in static, public labels can be remembered: the
  // username note and arbitrary user-entered text must not enter history.
  const owner = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const dock = [...document.querySelectorAll(".bottom-nav a[href]")];
  const publicLabels = [...main.querySelectorAll(".setting-name, .settings-group > h2, .fluid-motion label > span"),
    ...aboutLinks, about?.querySelector("h2")].filter(Boolean)
    .map(node => node.textContent.toLocaleLowerCase().trim());
  const safeQuery = value => {
    if (typeof value !== "string" || value.length > 80) return "";
    const text = value.toLocaleLowerCase().trim();
    return text && publicLabels.some(label => label.includes(text)) ? value : "";
  };
  document.addEventListener("click", event => {
    if (!main.isConnected || !owner || event.defaultPrevented ||
        event.button || event.altKey || event.ctrlKey ||
        event.metaKey || event.shiftKey) return;
    const link = event.target.closest("a[href]");
    if (!link || link.target || link.hasAttribute("download") ||
        link.origin !== location.origin || link.pathname === location.pathname) return;
    const query = safeQuery(search.value);
    try {
      history.replaceState({...history.state, orysaSettings:{
        owner, hash:location.hash, query,
        open:[...rows].filter(([,entry]) => entry.row.open).map(([key]) => key),
        about:aboutLinks.indexOf(link), panel:link.closest("details.setting")?.id,
        dock:dock.indexOf(link),
        y:search.value && !query ? null : scrollY
      }}, "");
    } catch {}
  }, true);
  const previous = history.state?.orysaSettings;
  if (owner && previous?.owner === owner && previous.hash === location.hash &&
      Array.isArray(previous.open)) {
    search.value = safeQuery(previous.query);
    for (const [key, entry] of rows) entry.row.open = previous.open.includes(key);
    filter();
    const link = Number.isInteger(previous.about) ? aboutLinks[previous.about] : null;
    const dockLink = Number.isInteger(previous.dock) ? dock[previous.dock] : null;
    const row = rows.get(previous.panel)?.row;
    const target = link?.getClientRects().length ? link :
      row?.getClientRects().length ? row.firstElementChild :
      dockLink?.getClientRects().length ? dockLink : search;
    target.focus({preventScroll:true});
    if (Number.isFinite(previous.y)) requestAnimationFrame(() =>
      requestAnimationFrame(() => window.scrollTo({top:previous.y, behavior:"instant"})));
  } else reveal();
  const version = main.querySelector(".app-version");
  if (version) main.append(version);
})();
