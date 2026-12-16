import {maskBackground} from "./item-cutout.js";
"use strict";
const $ = id => document.getElementById(id);
const photo = $("photo"), preview = $("preview"), file = $("file"), save = $("save");
const statusText = $("status"), toggle = $("toggle"), rights = $("rights");
let viewer, selected;
const remote = document.documentElement.hasAttribute("data-private");
const transfer = $("transfer");
const idle = remote ? "PNG надійде на приватний сервер лише після вашої згоди." : statusText.textContent;
if (remote) {
  $("mode").textContent = "Приватний сервер";
  $("transfer-label").hidden = false;
  $("transfer-label").append(" (" + document.documentElement.dataset.private + ")");
  statusText.textContent = idle;
}

// Re-encode pixels only. Do not pass the original file or its metadata to SSH.
function transferCanvas() {
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 1024 / Math.max(photo.naturalWidth, photo.naturalHeight));
  canvas.width = Math.max(1, Math.round(photo.naturalWidth * scale));
  canvas.height = Math.max(1, Math.round(photo.naturalHeight * scale));
  canvas.getContext("2d").drawImage(photo, 0, 0, canvas.width, canvas.height);
  return canvas;
}

const removeBg = $("remove-bg"), tolerance = $("tolerance");
let cutout;

function updateStart() {
  $("start").disabled = !selected || !rights.checked || (remote && !transfer.checked) || (removeBg.checked && !cutout);
}
function showCutout() {
  cutout?.remove();
  cutout = null;
  $("sensitivity").hidden = !removeBg.checked;
  if (removeBg.checked) {
    try { cutout = maskBackground(photo, tolerance.valueAsNumber, "Предмет без фону"); } catch { /* Keep the original available. */ }
  }
  if (cutout) $("stage").append(cutout);
  photo.hidden = !!cutout;
  statusText.textContent = cutout ? "Перевірте контур речі." : removeBg.checked ?
    "Не вдалося відділити предмет. Змініть чутливість або вимкніть видалення фону." :
    idle;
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
  transfer.checked = rights.checked = $("solid").checked = false;
  $("start").disabled = true;
  statusText.textContent = idle;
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
    updateStart();
  };
  photo.onerror = () => {
    reset();
    statusText.textContent = "Не вдалося прочитати зображення.";
  };
};
rights.onchange = transfer.onchange = updateStart;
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
  statusText.textContent = remote ? "Створюємо модель на приватному сервері…" : "Створюємо модель на цьому комп’ютері. Це може тривати кілька хвилин.";
  try {
    const pixels = cutout || (remote && transferCanvas());
    const body = pixels ? await new Promise(resolve => pixels.toBlob(resolve, "image/png")) : selected;
    if (!body) {
      statusText.textContent = "Не вдалося зберегти контур. Вимкніть видалення фону й повторіть.";
      return;
    }
    const result = await fetch("/convert", {
      method: "POST", body,
      headers: {"X-Orysa-Item":"approved", ...(remote ? {"X-Orysa-Transfer":"private"} : {}), "X-Solid":$("solid").checked ? "1" : "0"}
    });
    if (!result.ok) {
      statusText.textContent = ({
        502: "Приватний сервер не повернув модель. Перевірте підключення.",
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
