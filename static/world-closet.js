/* Quick fitting only exists in the owner's room. The full editor and the
   server remain responsible for inventory and the rest of the avatar. */
(() => {
  const closet = document.querySelector("#world-room .loft-closet");
  const canvas = document.querySelector("#world-room [data-avatar-hero]");
  if (!closet || !canvas) return;
  const uk = document.documentElement.lang === "uk";
  const title = uk ? "Гардероб" : "Wardrobe";
  const label = uk ? "Зберегти" : "Save";
  const editor = document.createElement("a");
  editor.href = "/avatar";
  editor.textContent = title;
  editor.title = uk ? "Відкрити весь гардероб" : "Open full wardrobe";
  const status = document.createElement("span");
  status.setAttribute("role", "status");
  const save = document.createElement("button");
  save.type = "button";
  save.textContent = label;
  save.className = "loft-save";
  const row = document.createElement("div");
  row.className = "loft-tops";
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", uk ? "Приміряти одяг" : "Try on tops");
  closet.append(editor, status, save, row);
  closet.hidden = false;

  let saved = JSON.parse(canvas.getAttribute("data-avatar-3d"));
  let selected = 0;
  let busy = false;
  // Only the shirt and T-shirt are free in every account. Include the
  // current top, even when the user is already wearing an unlocked item.
  const options = [
    [saved.top, saved.top_color, uk ? "Початковий одяг" : "Original top"],
    ["shirt", "#22252a", uk ? "Чорна сорочка" : "Black shirt"],
    ["tshirt", "#ffffff", uk ? "Біла футболка" : "White T-shirt"],
    ["tshirt", "#d64545", uk ? "Червона футболка" : "Red T-shirt"],
    ["shirt", "#3b6fd4", uk ? "Синя сорочка" : "Blue shirt"]
  ].filter(([top, color], index) =>
    !index || top !== saved.top || color !== saved.top_color).slice(0, 4);

  const buttons = options.map(([top, color, name], index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-label", name);
    button.title = name;
    addGarmentPicture(button, top);
    const image = button.querySelector(".garment-photo");
    image.style.setProperty("--loft-color", color);
    image.style.setProperty("--loft-position", image.style.backgroundPosition);
    button.addEventListener("click", () => {
      if (!busy && canvas.orysaViewer && index !== selected) {
        selected = index;
        status.textContent = "";
        refresh();
        canvas.orysaViewer.setConfig(draft());
      }
    });
    row.append(button);
    return button;
  });

  function draft() {
    const [top, top_color] = options[selected];
    return {...saved, top, top_color};
  }
  function refresh() {
    const ready = Boolean(canvas.orysaViewer);
    buttons.forEach((button, i) => {
      button.disabled = !ready || busy;
      button.setAttribute("aria-pressed", String(i === selected));
    });
    const [top, color] = options[selected];
    save.disabled = !ready || busy || (top === saved.top && color === saved.top_color);
    save.textContent = busy ? (uk ? "Зберігаю…" : "Saving…") : label;
  }

  row.addEventListener("keydown", event => {
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    const index = buttons.indexOf(event.target);
    const step = document.documentElement.dir === "rtl" ? -1 : 1;
    const next = {Home: 0, End: buttons.length - 1,
      ArrowRight: index + step, ArrowLeft: index - step}[event.key];
    if (!Number.isInteger(next)) return;
    event.preventDefault();
    buttons[(next + buttons.length) % buttons.length].focus({preventScroll: true});
  });

  save.addEventListener("click", async () => {
    if (busy || save.disabled) return;
    const submitted = draft();
    const restoreFocus = document.activeElement === save;
    busy = true;
    status.textContent = "";
    refresh();
    try {
      // Another tab may have changed the body, room or face since this
      // profile opened. Refuse to save a known stale snapshot.
      const name = location.pathname.split("/").filter(Boolean).pop();
      const response = await fetch("/api/avatar/" + name, {cache: "no-store"});
      const current = (await response.json()).avatar;
      if (!response.ok || !current) throw new Error();
      if (Object.keys(saved).some(key => current[key] !== saved[key])) {
        status.textContent = uk ? "Оновіть сторінку" : "Reload page";
        return;
      }
      const data = await postJson("/avatar/save", {avatar: submitted});
      if (!data.ok || !data.avatar) throw new Error();
      saved = data.avatar;
      canvas.setAttribute("data-avatar-3d", JSON.stringify(saved));
      canvas.dispatchEvent(new CustomEvent("orysa-saved", {detail: saved}));
      status.textContent = uk ? "Збережено" : "Saved";
    } catch {
      status.textContent = uk ? "Спробуйте ще" : "Try again";
    } finally {
      busy = false;
      refresh();
      leave();
      if (restoreFocus && document.activeElement === document.body && location.hash === "#world-room") {
        (save.disabled ? buttons[selected] : save).focus({preventScroll: true});
      }
    }
  });

  function leave() {
    if (location.hash === "#world-room" || busy) return;
    status.textContent = "";
    const index = options.findIndex(([top, color]) => top === saved.top && color === saved.top_color);
    if (index !== selected) {
      selected = index;
      canvas.orysaViewer?.setConfig({...saved});
      refresh();
    }
  }
  window.addEventListener("hashchange", leave);
  window.addEventListener("pageshow", leave);
  canvas.addEventListener("orysa-ready", refresh);
  refresh();
})();
