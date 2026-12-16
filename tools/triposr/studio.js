"use strict";
const $ = id => document.getElementById(id);
const photo = $("photo"), preview = $("preview"), file = $("file"), save = $("save");
const statusText = $("status"), toggle = $("toggle"), rights = $("rights");
let viewer, selected;

const removeBg = $("remove-bg"), tolerance = $("tolerance");
let cutout;

// Limit both the temporary flood-fill queue and the PNG sent to TripoSR.
function maskBackground() {
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 1024 / Math.max(photo.naturalWidth, photo.naturalHeight));
  const w = canvas.width = Math.max(1, Math.round(photo.naturalWidth * scale));
  const h = canvas.height = Math.max(1, Math.round(photo.naturalHeight * scale));
  const ctx = canvas.getContext("2d");
  ctx.drawImage(photo, 0, 0, w, h);
  const image = ctx.getImageData(0, 0, w, h);
  const pixels = image.data;
  const limit = Number(tolerance.value);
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
  canvas.setAttribute("aria-label", "Предмет без фону");
  return canvas;
}

function updateStart() {
  $("start").disabled = !selected || !rights.checked || (removeBg.checked && !cutout);
}
function showCutout() {
  cutout?.remove();
  cutout = null;
  $("sensitivity").hidden = !removeBg.checked;
  if (removeBg.checked) {
    try { cutout = maskBackground(); } catch { /* Keep the original available. */ }
  }
  if (cutout) $("stage").append(cutout);
  photo.hidden = !!cutout;
  statusText.textContent = cutout ? "Перевірте контур речі." : removeBg.checked ?
    "Не вдалося відділити предмет. Змініть чутливість або вимкніть видалення фону." :
    "Фото обробляється на цьому комп’ютері.";
  updateStart();
}
removeBg.onchange = tolerance.oninput = showCutout;

function reset() {
  cutout?.remove();
  cutout = null;
  removeBg.checked = false;
  tolerance.value = tolerance.defaultValue;
  $("background").hidden = $("sensitivity").hidden = true;
  viewer?.stop();
  viewer = selected = null;
  preview.replaceChildren();
  for (const [el, attribute] of [[photo, "src"], [save, "href"]]) {
    if (el.hasAttribute(attribute)) URL.revokeObjectURL(el.getAttribute(attribute));
    el.removeAttribute(attribute);
  }
  photo.hidden = preview.hidden = save.hidden = toggle.hidden = $("clear").hidden = true;
  $("help").hidden = $("settings").hidden = false;
  $("choose").textContent = "Вибрати зображення";
  rights.checked = $("solid").checked = false;
  $("start").disabled = true;
  statusText.textContent = "Фото обробляється на цьому комп’ютері.";
}

$("clear").onclick = () => { reset(); $("choose").focus(); };
$("choose").onclick = () => file.click();
file.onchange = () => {
  const next = file.files[0];
  file.value = "";
  if (!next) return;
  reset();
  if (!["image/jpeg", "image/png", "image/webp"].includes(next.type) ||
      !next.size || next.size > 10 * 1024 * 1024) {
    statusText.textContent = "Виберіть PNG, JPG або WebP до 10 МБ.";
    return;
  }
  photo.src = URL.createObjectURL(next);
  photo.onload = () => {
    if (photo.naturalWidth * photo.naturalHeight > 16000000) {
      reset();
      statusText.textContent = "Зменште зображення до 16 Мп.";
      return;
    }
    selected = next;
    $("background").hidden = false;
    $("help").hidden = true;
    photo.hidden = $("clear").hidden = false;
    $("choose").textContent = "Замінити";
    $("start").disabled = !rights.checked;
  };
  photo.onerror = () => {
    reset();
    statusText.textContent = "Не вдалося прочитати зображення.";
  };
};
rights.onchange = updateStart;
toggle.onclick = () => {
  photo.hidden = !photo.hidden;
  preview.hidden = !photo.hidden;
  toggle.textContent = photo.hidden ? "Показати фото" : "Показати 3D";
};
$("start").onclick = async () => {
  if ($("start").disabled) return;
  const controls = document.querySelectorAll("button,input");
  controls.forEach(el => el.disabled = true);
  $("stage").setAttribute("aria-busy", "true");
  statusText.textContent = "Створюємо модель на цьому комп’ютері. Це може тривати кілька хвилин.";
  try {
    const body = cutout ? await new Promise(resolve => cutout.toBlob(resolve, "image/png")) : selected;
    if (!body) {
      statusText.textContent = "Не вдалося зберегти контур. Вимкніть видалення фону й повторіть.";
      return;
    }
    const result = await fetch("/convert", {
      method: "POST", body,
      headers: {"X-Orysa-Item":"approved", "X-Solid":$("solid").checked ? "1" : "0"}
    });
    if (!result.ok) {
      statusText.textContent = ({
        409: "Уже створюється інша модель. Спробуйте пізніше.",
        422: "Не вдалося відтворити форму. Спробуйте чіткіше зображення."
      })[result.status] || "Перевірте локальну інсталяцію TripoSR.";
      return;
    }
    save.href = URL.createObjectURL(await result.blob());
    cutout?.remove();
    cutout = null;
    photo.hidden = false;
    $("settings").hidden = true;
    save.hidden = false;
    const canvas = document.createElement("canvas");
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Реконструкція речі");
    preview.replaceChildren(canvas);
    preview.hidden = false;
    viewer = await OrysaAvatar3D.mountItem3D(canvas, {src:save.href, useModelColors:true, yaw:Math.PI});
    photo.hidden = true;
    toggle.hidden = false;
    toggle.textContent = "Показати фото";
    statusText.textContent = "Готово. Порівняйте форму й кольори з оригіналом.";
  } catch {
    preview.hidden = true;
    statusText.textContent = save.hidden ? "Перевірте, чи працює локальна студія." :
      "3D-перегляд недоступний. Модель можна завантажити.";
  } finally {
    controls.forEach(el => el.disabled = false);
    $("stage").removeAttribute("aria-busy");
  }
};
