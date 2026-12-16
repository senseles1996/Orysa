// Limit both the temporary flood-fill queue and the PNG sent to TripoSR.
export function maskBackground(photo, limit, label, crop) {
  const {x, y, w:width, h:height} = crop || {x:0, y:0, w:photo.naturalWidth, h:photo.naturalHeight};
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 1024 / Math.max(width, height));
  const w = canvas.width = Math.max(1, Math.round(width * scale));
  const h = canvas.height = Math.max(1, Math.round(height * scale));
  const ctx = canvas.getContext("2d");
  ctx.drawImage(photo, x, y, width, height, 0, 0, w, h);
  const image = ctx.getImageData(0, 0, w, h);
  const pixels = image.data;
  const corners = [0, w - 1, w * (h - 1), w * h - 1];
  const matches = (a, b) => pixels[4*a+3] === 255 && pixels[4*b+3] === 255 &&
    Math.abs(pixels[4*a] - pixels[4*b]) <= limit &&
    Math.abs(pixels[4*a+1] - pixels[4*b+1]) <= limit &&
    Math.abs(pixels[4*a+2] - pixels[4*b+2]) <= limit;
  const bg = corners.find(i => corners.filter(j => matches(i, j)).length >= 3);
  if (bg === undefined) return null;
  const queue = new Uint32Array(w * h);
  const seen = new Uint8Array(w * h);
  let tail = 0;
  function visit(i) {
    if (seen[i]) return;
    seen[i] = 1;
    if (matches(i, bg)) queue[tail++] = i;
  }
  for (let x = 0; x < w; x++) { visit(x); visit(w * (h - 1) + x); }
  for (let y = 0; y < h; y++) { visit(y * w); visit(y * w + w - 1); }
  // Walk only edge-connected pixels, preserving light details inside the object.
  for (let head = 0; head < tail; head++) {
    const i = queue[head];
    if (i % w) visit(i - 1);
    if (i % w < w - 1) visit(i + 1);
    if (i >= w) visit(i - w);
    if (i < w * (h - 1)) visit(i + w);
  }
  if (tail === w * h) return null;
  for (let i = 0; i < tail; i++) pixels[4*queue[i]+3] = 0;
  ctx.putImageData(image, 0, 0);
  canvas.id = "cutout";
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", label);
  return canvas;
}

export function openCutout(title, closeLabel) {
  const uk = document.documentElement.lang === "uk";
  const dialog = document.createElement("dialog");
  dialog.className = "item-viewer item-cutout";
  dialog.setAttribute("aria-label", title);
  function add(tag, text = "") {
    const node = document.createElement(tag);
    node.textContent = text;
    dialog.append(node);
    return node;
  }
  const heading = add("strong", title);
  const close = add("button", closeLabel);
  close.className = "btn btn-secondary";
  close.onclick = () => draft ? finishCrop(false) : dialog.close();
  add("p", uk ? "Власна річ на однотонному фоні, без людей. Обробка на пристрої." :
    "Your item on a plain background without people. Processed on this device.");
  const frame = add("div");
  frame.className = "item-viewer-frame";
  const choose = add("button", uk ? "Вибрати фото" : "Choose photo");
  choose.className = "btn btn-secondary";
  const file = add("input");
  file.type = "file";
  file.accept = "image/jpeg,image/png,image/webp";
  file.hidden = true;
  const label = add("label", uk ? "Чутливість" : "Sensitivity");
  const range = document.createElement("input");
  range.type = "range";
  range.min = 3;
  range.max = 90;
  range.value = 32;
  label.append(range);
  const status = add("p");
  status.setAttribute("role", "status");
  const save = add("a", uk ? "Зберегти PNG" : "Save PNG");
  save.className = "btn btn-primary";
  save.download = "orysa-item.png";
  const share = add("button", uk ? "Поділитися" : "Share");
  share.className = "btn btn-secondary";
  const actions = add("div");
  actions.className = "cutout-actions";
  actions.append(save, share);
  const hint = uk ? "Відкрийте PNG у студії TripoSR на комп’ютері для створення 3D." :
    "Open the PNG in TripoSR Studio on your computer to create a 3D model.";
  const invalid = uk ? "Виберіть JPG, PNG або WebP до 10 МіБ і 16 Мп." :
    "Choose a JPG, PNG or WebP up to 10 MiB and 16 MP.";
  let photo, prepared, revision = 0;
  let crop, draft, drag;
  const edit = add("button", uk ? "Кадрувати" : "Crop");
  edit.className = "btn btn-secondary";
  const tools = add("div");
  tools.className = "cutout-actions";
  frame.after(tools);
  tools.append(choose, edit);
  const zoomLabel = add("label", uk ? "Масштаб" : "Zoom");
  const zoom = document.createElement("input");
  zoom.type = "range";
  zoom.min = 100;
  zoom.max = 400;
  zoom.step = 5;
  const percent = document.createElement("span");
  percent.setAttribute("aria-hidden", "true");
  zoomLabel.append(zoom, percent);
  label.after(zoomLabel);
  const preview = document.createElement("canvas");
  preview.tabIndex = 0;
  preview.className = "crop-preview";
  preview.setAttribute("aria-label", uk ? "Пересувайте фото стрілками" : "Move photo with arrow keys");
  function paint() {
    percent.textContent = draft.zoom + "%";
    zoom.setAttribute("aria-valuetext", percent.textContent);
    const {naturalWidth:w, naturalHeight:h} = photo;
    const scale = Math.min(1, 768 / Math.max(w, h));
    const width = Math.max(1, Math.round(w * scale)), height = Math.max(1, Math.round(h * scale));
    if (preview.width !== width) preview.width = width;
    if (preview.height !== height) preview.height = height;
    const ctx = preview.getContext("2d");
    ctx.clearRect(0, 0, width, height);
    ctx.drawImage(photo, draft.x, draft.y, draft.w, draft.h,
      0, 0, preview.width, preview.height);
  }
  function move(x, y) {
    draft.x = Math.max(0, Math.min(photo.naturalWidth - draft.w, Math.round(x)));
    draft.y = Math.max(0, Math.min(photo.naturalHeight - draft.h, Math.round(y)));
    paint();
  }
  zoom.oninput = () => {
    const cx = draft.x + draft.w / 2, cy = draft.y + draft.h / 2;
    draft.zoom = zoom.valueAsNumber;
    draft.w = Math.max(1, Math.round(photo.naturalWidth * 100 / draft.zoom));
    draft.h = Math.max(1, Math.round(photo.naturalHeight * 100 / draft.zoom));
    move(cx - draft.w / 2, cy - draft.h / 2);
  };
  preview.onpointerdown = e => {
    if (!e.isPrimary || e.button !== 0) return;
    const box = preview.getBoundingClientRect();
    const ratio = Math.max(draft.w / box.width, draft.h / box.height);
    drag = {id:e.pointerId, startX:e.clientX, startY:e.clientY, x:draft.x, y:draft.y, ratio};
    preview.setPointerCapture(e.pointerId);
  };
  preview.onpointermove = e => {
    if (drag?.id !== e.pointerId) return;
    move(drag.x - (e.clientX - drag.startX) * drag.ratio,
         drag.y - (e.clientY - drag.startY) * drag.ratio);
  };
  preview.onlostpointercapture = e => { if (drag?.id === e.pointerId) drag = null; };
  preview.onkeydown = e => {
    const step = {ArrowLeft:[1,0], ArrowRight:[-1,0], ArrowUp:[0,1], ArrowDown:[0,-1]}[e.key];
    if (!step) return;
    e.preventDefault();
    move(draft.x + step[0] * Math.ceil(draft.w / 30), draft.y + step[1] * Math.ceil(draft.h / 30));
  };
  function finishCrop(apply) {
    if (apply) crop = draft;
    drag = draft = null;
    heading.textContent = title;
    close.textContent = closeLabel;
    edit.className = "btn btn-secondary";
    zoomLabel.hidden = true;
    label.hidden = false;
    choose.textContent = uk ? "Вибрати фото" : "Choose photo";
    edit.textContent = uk ? "Кадрувати" : "Crop";
    dialog.classList.remove("cropping");
    render();
    edit.focus({preventScroll:true});
  }
  edit.onclick = () => {
    if (draft) return finishCrop(true);
    clearSave();
    draft = {...crop};
    heading.textContent = uk ? "Кадр" : "Crop";
    close.textContent = uk ? "Скасувати" : "Cancel";
    edit.className = "btn btn-primary";
    zoom.value = draft.zoom;
    label.hidden = true;
    zoomLabel.hidden = false;
    choose.textContent = uk ? "Скинути" : "Reset";
    edit.textContent = uk ? "Готово" : "Done";
    status.textContent = uk ? "Збільште й пересуньте фото. Залиште трохи фону навколо речі." :
      "Zoom and drag the photo. Leave a little background around the item.";
    dialog.classList.add("cropping");
    frame.replaceChildren(preview);
    paint();
    zoom.focus({preventScroll:true});
  };
  choose.onclick = () => {
    if (!draft) return file.click();
    zoom.value = 100;
    zoom.oninput();
  };
  dialog.oncancel = e => {
    if (draft) { e.preventDefault(); finishCrop(false); }
  };
  share.onclick = async () => {
    if (!prepared || share.disabled) return;
    const current = revision;
    share.disabled = true;
    status.textContent = hint;
    try {
      await navigator.share({files: [prepared]});
    } catch (error) {
      if (current === revision && error?.name !== "AbortError") {
        status.textContent = uk ? "Не вдалося поділитися. Збережіть PNG." :
          "Could not share. Save the PNG instead.";
      }
    } finally {
      if (current === revision) share.disabled = false;
    }
  };
  function clearSave() {
    revision++;
    if (save.hasAttribute("href")) URL.revokeObjectURL(save.href);
    save.removeAttribute("href");
    prepared = null;
    actions.hidden = share.hidden = true;
    share.disabled = false;
  }
  function reset() {
    clearSave();
    frame.replaceChildren();
    crop = draft = drag = null;
    edit.hidden = zoomLabel.hidden = true;
    frame.hidden = label.hidden = true;
    if (photo) URL.revokeObjectURL(photo.src);
    photo = null;
    status.textContent = "";
  }
  function render() {
    clearSave();
    const current = revision;
    let canvas;
    try {
      canvas = maskBackground(photo, range.valueAsNumber, uk ? "Річ без фону" : "Item without background", crop);
      frame.replaceChildren(canvas || photo);
      if (!canvas) {
        status.textContent = uk ? "Змініть чутливість або виберіть фото з рівним фоном." :
          "Adjust sensitivity or choose a plain background.";
        return;
      }
      status.textContent = hint;
      canvas.toBlob(blob => {
        if (current !== revision || !dialog.open) return;
        if (!blob) { status.textContent = invalid; return; }
        save.href = URL.createObjectURL(blob);
        actions.hidden = false;
        if (!navigator.share || !navigator.canShare) return;
        try {
          const png = new File([blob], save.download, {type: "image/png"});
          if (navigator.canShare({files: [png]})) {
            prepared = png;
            share.hidden = false;
          }
        } catch { /* The download is available even when file sharing is blocked. */ }
      }, "image/png");
    } catch {
      reset();
      status.textContent = invalid;
    }
  }
  range.oninput = render;
  file.onchange = async () => {
    const next = file.files[0];
    file.value = "";
    if (!next) return;
    reset();
    const current = revision;
    if (!file.accept.split(",").includes(next.type) || !next.size || next.size > 10 * 1024 * 1024) {
      status.textContent = invalid;
      return;
    }
    photo = new Image();
    photo.alt = uk ? "Вихідне фото" : "Original photo";
    photo.src = URL.createObjectURL(next);
    try { await photo.decode(); } catch {
      if (current === revision) { reset(); status.textContent = invalid; }
      return;
    }
    if (!dialog.open || current !== revision) return;
    if (photo.naturalWidth * photo.naturalHeight > 16000000) {
      reset();
      status.textContent = invalid;
      return;
    }
    crop = {x:0, y:0, w:photo.naturalWidth, h:photo.naturalHeight, zoom:100};
    frame.hidden = label.hidden = edit.hidden = false;
    range.value = 32;
    render();
  };
  dialog.onclose = () => { reset(); dialog.remove(); };
  reset();
  document.body.append(dialog);
  dialog.showModal();
  choose.focus();
}
