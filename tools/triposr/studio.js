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

// Read only the appearance exported by Orysa. Never load scene URLs or
// forward the file, embedded buffers or profile settings to the worker.
const avatarFile = $("avatar-file"), selectAvatar = $("avatar-select");
const fitting = $("fitting"), switchView = $("switch-view"), avatarInfo = $("avatar-info");
const initialInfo = avatarInfo.textContent;
let appearance, dressed, garment;

function readAppearance(doc) {
  const source = doc?.extras?.orysaAvatarConfig;
  if (doc?.asset?.generator !== "Orysa avatar exporter" || doc.asset.version !== "2.0" ||
      !["male", "female"].includes(source?.body)) throw Error();
  const config = {body:source.body, top:"jacket"};
  const fields = {
    hair_style:["short","long","bun","mohawk","bald","buzz","ponytail"],
    bottoms:["jeans","trousers","shorts","skirt","cargo"],
    shoes:["sneakers","boots","shoes","sandals","platform"],
    accessory:["none","glasses","sunglasses","cap","headphones","backpack","watch"]
  };
  for (const [key, choices] of Object.entries(fields)) {
    if (choices.includes(source[key])) config[key] = source[key];
  }
  for (const key of ["skin_tone","hair_color","eye_color","bottom_color","shoe_color","accessory_color"]) {
    if (typeof source[key] === "string" && /^#[0-9a-f]{6}$/i.test(source[key])) config[key] = source[key];
  }
  for (const key of ["build","face_width","face_length","jaw_width","cheek_full"]) {
    if (Number.isFinite(source[key])) config[key] = source[key];
  }
  return config;
}

function clearFitting() {
  dressed?.stop();
  dressed = null;
  fitting.replaceChildren();
  fitting.hidden = switchView.hidden = true;
  avatarInfo.textContent = appearance ? "Після генерації куртка з’явиться на вашому аватарі." : initialInfo;
}

function showModel(onAvatar) {
  photo.hidden = true;
  preview.hidden = onAvatar;
  fitting.hidden = !onAvatar;
  toggle.textContent = "Показати фото";
  switchView.textContent = onAvatar ? "Лише куртка" : "На аватарі";
}

async function dress() {
  if (!appearance || !garment) return;
  clearFitting();
  avatarInfo.textContent = "Одягаємо аватара…";
  const canvas = document.createElement("canvas");
  canvas.tabIndex = 0;
  canvas.setAttribute("aria-label", "Аватар у куртці. Поверніть пальцем або стрілками.");
  fitting.append(canvas);
  showModel(true);
  try {
    dressed = await OrysaAvatar3D.mountAvatar3D(canvas, appearance, garment);
    window.OrysaApplyFaceShape(dressed, appearance);
    dressed.camera.zoom = .9;
    dressed.camera.updateProjectionMatrix();
    switchView.hidden = false;
    avatarInfo.textContent = "Примірка · Крій куртки Orysa";
  } catch {
    clearFitting();
    showModel(false);
    avatarInfo.textContent = "Не вдалося одягнути аватара. Виберіть файл аватара повторно.";
  }
}

selectAvatar.onclick = () => avatarFile.click();
avatarFile.onchange = async () => {
  const file = avatarFile.files[0];
  avatarFile.value = "";
  if (!file) return;
  const controls = document.querySelectorAll("button,input");
  controls.forEach(el => el.disabled = true);
  try {
    if (!/\.gltf$/i.test(file.name) || file.size > 8 * 1024 * 1024) throw Error();
    appearance = readAppearance(JSON.parse(await file.text()));
    $("avatar-remove").hidden = false;
    selectAvatar.textContent = "Інший аватар";
    clearFitting();
    await dress();
  } catch {
    avatarInfo.textContent = "Виберіть файл orysa-avatar.gltf, експортований з Orysa.";
  } finally {
    controls.forEach(el => el.disabled = false);
    updateStart();
  }
};
switchView.onclick = () => showModel(fitting.hidden);
function forgetAvatar() {
  appearance = null;
  clearFitting();
  $("avatar-remove").hidden = true;
  selectAvatar.textContent = "Приміряти як куртку";
}
$("avatar-remove").onclick = () => {
  forgetAvatar();
  if (garment) showModel(false);
  selectAvatar.focus();
};

function reset() {
  clearFitting();
  garment = null;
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

$("clear").onclick = () => { forgetAvatar(); reset(); $("choose").focus(); };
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
  if (!photo.hidden) {
    showModel(!!dressed);
    return;
  }
  preview.hidden = fitting.hidden = true;
  photo.hidden = false;
  toggle.textContent = "Показати 3D";
  switchView.textContent = "На аватарі";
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
      const bytes = await model.arrayBuffer();
      viewer = await OrysaAvatar3D.mountItem3D(canvas, {
        studioBytes:bytes, useModelColors:true, yaw:Math.PI
      });
      garment = bytes;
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
    await dress();
  } catch {
    preview.hidden = true;
    statusText.textContent = "Перевірте, чи працює локальна студія.";
  } finally {
    controls.forEach(el => el.disabled = false);
    updateStart();
    $("stage").removeAttribute("aria-busy");
  }
};
