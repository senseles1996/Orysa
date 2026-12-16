import {maskBackground} from "./item-cutout.js";
"use strict";
const $ = id => document.getElementById(id);
const photo = $("photo"), preview = $("preview"), file = $("file"), save = $("save");
const statusText = $("status"), toggle = $("toggle"), rights = $("rights");
let viewer, selected;
const remote = document.documentElement.hasAttribute("data-private");
const transfer = $("transfer"), sample = $("sample");
const idle = remote ? "PNG надійде на приватний сервер лише після вашої згоди." : statusText.textContent;
sample.hidden = false;
if (remote) {
  sample.textContent = "Перевірити сервер на куртці Orysa";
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
  sample.hidden = false;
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
  sample.hidden = true;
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
$("start").onclick = () => generate(false);
sample.onclick = () => generate(true);
async function generate(test) {
  if (test ? sample.hidden || sample.disabled : $("start").disabled) return;
  const started = performance.now();
  const controls = document.querySelectorAll("button,input");
  controls.forEach(el => el.disabled = true);
  $("stage").setAttribute("aria-busy", "true");
  statusText.textContent = test ? (remote ? "Надсилаємо лише тестову куртку Orysa. Створюємо 3D…" :
    "Створюємо 3D із тестової куртки Orysa…") :
    remote ? "Створюємо модель на приватному сервері…" : "Створюємо модель на цьому комп’ютері. Це може тривати кілька хвилин.";
  try {
    const pixels = !test && (cutout || (remote && transferCanvas()));
    const body = pixels ? await new Promise(resolve => pixels.toBlob(resolve, "image/png")) : selected;
    if (!test && !body) {
      statusText.textContent = "Не вдалося зберегти контур. Вимкніть видалення фону й повторіть.";
      return;
    }
    const result = await fetch(test ? "/sample" : "/convert", test ? {
      method: "POST", headers: {"X-Orysa-Item":"approved", "X-Orysa-Transfer":"sample"}
    } : {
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
    const model = await result.blob();
    const seconds = ((performance.now() - started) / 1000).toFixed(1);
    const canvas = document.createElement("canvas");
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "Реконструкція речі");
    preview.replaceChildren(canvas);
    preview.hidden = false;
    try {
      viewer = await OrysaAvatar3D.mountItem3D(canvas, {
        studioBytes:await model.arrayBuffer(), useModelColors:true, yaw:Math.PI
      });
    } catch (error) {
      preview.hidden = true;
      if (error.name === "StudioFormatError") {
        statusText.textContent = "Формат моделі не підтримується. Перевірте версію студії.";
        return;
      }
    }
    save.href = URL.createObjectURL(model);
    cutout?.remove();
    cutout = null;
    photo.hidden = test;
    sample.hidden = $("help").hidden = $("settings").hidden = true;
    $("clear").hidden = false;
    save.hidden = false;
    if (!viewer) {
      statusText.textContent = "3D-перегляд недоступний. Модель можна завантажити.";
      return;
    }
    photo.hidden = true;
    toggle.hidden = test;
    toggle.textContent = "Показати фото";
    statusText.textContent = test ? "Куртка Orysa готова за " + seconds + " с." :
      "Готово. Порівняйте форму й кольори з оригіналом.";
  } catch {
    preview.hidden = true;
    statusText.textContent = "Перевірте, чи працює локальна студія.";
  } finally {
    controls.forEach(el => el.disabled = false);
    updateStart();
    $("stage").removeAttribute("aria-busy");
  }
};
