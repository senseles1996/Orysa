import {maskBackground} from "./item-cutout.js";
"use strict";
const $ = id => document.getElementById(id);
const photo = $("photo"), preview = $("preview"), file = $("file"), save = $("save");
const statusText = $("status"), toggle = $("toggle"), rights = $("rights");
let viewer, selected;

const removeBg = $("remove-bg"), tolerance = $("tolerance");
let cutout;

function updateStart() {
  $("start").disabled = !selected || !rights.checked || (removeBg.checked && !cutout);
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
