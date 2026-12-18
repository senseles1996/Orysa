// Work on a snapshot. Only an explicit choice goes back through the editor.
export function openShowroom({trigger, garments, draft, field, choose, load3D, uk}) {
  if (!garments.length) return;
  const t = (ua, en) => uk ? ua : en;
  const dialog = document.createElement("dialog");
  dialog.className = "showroom";
  dialog.setAttribute("aria-label", t("Мої речі", "My items"));
  dialog.innerHTML = `
    <header><strong></strong><button type="button" class="sr-close" autofocus>×</button></header>
    <section class="sr-stage">
      <div class="sr-rack" tabindex="0" role="group"></div>
      <canvas hidden tabindex="0"></canvas>
    </section>
    <section class="sr-selection">
      <button type="button" class="sr-prev">‹</button>
      <div aria-live="polite"><small></small><h2></h2></div>
      <button type="button" class="sr-next">›</button>
    </section>
    <p role="status"></p>
    <footer><button type="button" class="btn btn-secondary" hidden></button>
      <button type="button" class="btn btn-primary"></button></footer>`;
  const get = selector => dialog.querySelector(selector);
  const rack = get(".sr-rack"), canvas = get("canvas"), message = get("p");
  const prev = get(".sr-prev"), next = get(".sr-next"), close = get(".sr-close");
  const back = get(".btn-secondary"), action = get(".btn-primary");
  const title = t("Мої речі", "My items");
  get("strong").textContent = title;
  rack.setAttribute("aria-label", t("Мої речі", "My clothes"));
  close.setAttribute("aria-label", t("Закрити", "Close"));
  prev.setAttribute("aria-label", t("Попередня річ", "Previous item"));
  next.setAttribute("aria-label", t("Наступна річ", "Next item"));
  canvas.setAttribute("aria-label", t("Поверніть аватара пальцем або стрілками", "Rotate with a swipe or arrow keys"));
  back.textContent = t("Колекція", "Collection");
  let index = Math.max(0, garments.findIndex(el => el.dataset.avatarField === field &&
    el.getAttribute("aria-pressed") === "true"));
  let viewer, busy = false, fitting = false;
  const labels = {top:t("Верх", "Tops"), bottoms:t("Низ", "Bottoms"), shoes:t("Взуття", "Shoes")};
  const items = garments.map((source, n) => {
    const item = document.createElement("button");
    item.type = "button";
    item.tabIndex = -1;
    item.setAttribute("aria-label", source.textContent.trim());
    if (source.dataset.avatarField === "top") {
      item.innerHTML = '<svg viewBox="0 0 240 88" fill="none" aria-hidden="true"><path d="M109 13a11 11 0 1 1 16 10l-5 4v13L61 79h118l-59-39" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    }
    item.append(source.querySelector(".garment-photo").cloneNode());
    item.onclick = () => n === index ? fit() : go(n);
    rack.append(item);
    return item;
  });
  function label(n) {
    index = n;
    const category = garments[n].dataset.avatarField;
    rack.dataset.category = category;
    get("small").textContent = labels[category] + " · " + (index + 1) + " / " + items.length;
    get("h2").textContent = items[index].getAttribute("aria-label");
    items.forEach((item, i) => item.setAttribute("aria-current", String(i === index)));
  }
  function center() {
    const el = items[index];
    rack.scrollLeft = el.offsetLeft + (el.offsetWidth - rack.clientWidth) / 2;
  }
  function collection() {
    fitting = false;
    canvas.hidden = back.hidden = true;
    rack.hidden = false;
    action.textContent = t("Приміряти", "Try on");
    message.textContent = t("Примірка у кольорі вашого образу", "Try on in your current outfit colour");
    label(index);
    center();
  }
  async function fit(n = index) {
    if (busy || !dialog.open) return;
    const {avatarField, avatarValue} = garments[n].dataset;
    const look = {...draft, [avatarField]:avatarValue, pose:"idle", scene:"studio"};
    const restoreFocus = dialog.contains(document.activeElement);
    const initiator = document.activeElement;
    busy = true;
    action.disabled = prev.disabled = next.disabled = back.disabled = true;
    message.textContent = t("Приміряємо…", "Trying on…");
    try {
      await load3D();
      if (!dialog.open) return;
      rack.hidden = true;
      canvas.hidden = false;
      if (!viewer) {
        const model = await window.OrysaAvatar3D.mountAvatar3D(canvas, look);
        if (!dialog.open) { model.stop(); return; }
        viewer = model;
        viewer.camera.zoom = .92;
        viewer.camera.updateProjectionMatrix();
      } else await viewer.setConfig(look);
      if (!dialog.open) return;
      window.OrysaApplyFaceShape(viewer, look);
      viewer.setZoom(avatarField === "shoes" ? "shoes" : 1);
      label(n);
      fitting = true;
      back.hidden = false;
      action.textContent = t("До редактора", "Use in editor");
      message.textContent = t("Примірка без збереження", "Preview only");
    } catch {
      if (!dialog.open) return;
      collection();
      message.textContent = t("Не вдалося завантажити 3D. Спробуйте ще раз.", "3D could not load. Try again.");
    } finally {
      busy = false;
      action.disabled = prev.disabled = next.disabled = back.disabled = false;
      if (restoreFocus && dialog.open && document.activeElement === document.body) {
        (initiator === next || initiator === prev ? initiator : action).focus({preventScroll:true});
      }
    }
  }
  function go(n) {
    if (busy) return;
    n = (n + items.length) % items.length;
    if (fitting) return fit(n);
    label(n);
    center();
  }
  rack.onscroll = () => {
    if (rack.hidden || busy) return;
    const middle = rack.scrollLeft + rack.clientWidth / 2;
    const nearest = items.findIndex(el => el.offsetLeft <= middle && middle < el.offsetLeft + el.offsetWidth);
    if (nearest >= 0 && nearest !== index) label(nearest);
  };
  rack.onkeydown = e => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fit();
    } else if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      go(index + (e.key === "ArrowRight" ? 1 : -1));
    }
  };
  prev.onclick = () => go(index - 1);
  next.onclick = () => go(index + 1);
  action.onclick = () => {
    if (!fitting) return fit();
    dialog.close();
    choose(garments[index]);
  };
  back.onclick = () => { collection(); rack.focus({preventScroll:true}); };
  close.onclick = () => dialog.close();
  const resize = new ResizeObserver(() => { if (!rack.hidden) center(); });
  const dismiss = () => dialog.close();
  window.addEventListener("pagehide", dismiss);
  dialog.addEventListener("close", () => {
    window.removeEventListener("pagehide", dismiss);
    resize.disconnect();
    viewer?.stop();
    dialog.remove();
    trigger.focus({preventScroll:true});
  }, {once:true});
  document.body.append(dialog);
  dialog.showModal();
  collection();
  resize.observe(rack);
}
