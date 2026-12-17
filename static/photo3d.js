/* Фото → 3D-образ: обробка ЛИШЕ на пристрої (висновок помічника №54).
 *
 * Фото не надсилається на сервер і не зберігається: пікселі читаються
 * в памʼять canvas, після оцінки canvas і bitmap одразу очищаються.
 * На сервер ідуть тільки параметри образу, які людина бачить і
 * підтверджує вручну (тон, волосся, пропорції обличчя).
 *
 * Якщо поруч лежить локальний чанк MediaPipe Face Landmarker
 * (/static/vendor/mediapipe-face.js, без CDN), пропорції рахуються з
 * 478 лендмарків; лендмарки теж не зберігаються й не надсилаються.
 * Без чанка працює власна оцінка пропорцій за областю шкіри.
 */
(function () {
"use strict";

const clampFace = (v) => Math.min(1.15, Math.max(0.85, v));

// Inspect only the container dimensions. Do not parse or retain EXIF.
// An unknown header keeps the existing post-decode size check.
const imageSize = bytes => {
  const d = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (d.byteLength < 12) return null;
  const magic = d.getUint32(0);
  if (magic === 0x89504e47 && d.getUint32(4) === 0x0d0a1a0a &&
      d.byteLength >= 24 && d.getUint32(12) === 0x49484452)
    return [d.getUint32(16), d.getUint32(20)];
  if (magic === 0x47494638) return [d.getUint16(6, true), d.getUint16(8, true)];
  if (magic === 0x52494646 && d.getUint32(8) === 0x57454250 && d.byteLength >= 30) {
    const chunk = d.getUint32(12);
    if (chunk === 0x56503858) // VP8X
      return [1 + (d.getUint32(24, true) & 0xffffff), 1 + (d.getUint32(26, true) >>> 8)];
    if (chunk === 0x5650384c && bytes[20] === 0x2f) { // VP8L
      const packed = d.getUint32(21, true);
      return [1 + (packed & 0x3fff), 1 + ((packed >>> 14) & 0x3fff)];
    }
    if (chunk === 0x56503820) // VP8
      return [d.getUint16(26, true) & 0x3fff, d.getUint16(28, true) & 0x3fff];
  }
  if (d.getUint16(0) !== 0xffd8) return null;
  // JPEG marker lengths include their own two length bytes.
  let pos = 2;
  while (pos < bytes.length && bytes[pos] === 0xff) {
    while (bytes[pos] === 0xff) pos++;
    const marker = bytes[pos++];
    if (pos + 2 > bytes.length || marker === 0xda || marker === 0xd9) break;
    const size = d.getUint16(pos);
    if (size < 2) break;
    if (marker >= 0xc0 && marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marker)) {
      if (size < 8 || pos + 7 > bytes.length) break;
      return [d.getUint16(pos + 5), d.getUint16(pos + 3)];
    }
    pos += size;
  }
  return null;
};

const maxPixels = 48000000;
const decodeOptions = async file => {
  const bytes = new Uint8Array(await file.slice(0, 256 * 1024).arrayBuffer());
  try {
    const size = imageSize(bytes);
    if (!size) return {};
    const [w, h] = size;
    if (!w || !h || w * h > maxPixels) throw new RangeError();
    // One axis preserves aspect ratio even when the decoder rotates the image.
    if (Math.min(w, h) > 512) return {resizeWidth:512, resizeQuality:"high"};
    return {};
  } finally {
    bytes.fill(0);
  }
};

const hexRgb = (hex) => [
  parseInt(hex.slice(1, 3), 16),
  parseInt(hex.slice(3, 5), 16),
  parseInt(hex.slice(5, 7), 16),
];

const nearestPalette = (rgb, palette) => {
  let best = palette[0], bestDist = Infinity;
  for (const hex of palette) {
    const p = hexRgb(hex);
    const d = (rgb[0] - p[0]) ** 2 + (rgb[1] - p[1]) ** 2 + (rgb[2] - p[2]) ** 2;
    if (d < bestDist) { bestDist = d; best = hex; }
  }
  return best;
};

/* Медіанний колір у відносному прямокутнику зображення. */
const medianBox = (data, w, h, x0, x1, y0, y1) => {
  const rs = [], gs = [], bs = [];
  const xa = Math.floor(w * x0), xb = Math.max(xa + 1, Math.floor(w * x1));
  const ya = Math.floor(h * y0), yb = Math.max(ya + 1, Math.floor(h * y1));
  for (let y = ya; y < yb; y += 2) {
    for (let x = xa; x < xb; x += 2) {
      const i = (y * w + x) * 4;
      if (data[i + 3] === 0) continue;
      rs.push(data[i]); gs.push(data[i + 1]); bs.push(data[i + 2]);
    }
  }
  const med = (a) => a.sort((p, q) => p - q)[Math.floor(a.length / 2)] || 0;
  return [med(rs), med(gs), med(bs)];
};

/* Пропорції з області шкіри: ширина/висота обличчя та ширина щелепи.
 * Орієнтир типового обличчя: ширина ≈ 0.72 висоти. */
const proportionsFromSkin = (data, w, h, skin) => {
  let minX = w, maxX = 0, minY = h, maxY = 0, found = 0;
  const jawRows = {};
  for (let y = Math.floor(h * 0.08); y < h * 0.92; y += 2) {
    let rowMin = w, rowMax = 0;
    for (let x = Math.floor(w * 0.12); x < w * 0.88; x += 2) {
      const i = (y * w + x) * 4;
      const d = Math.abs(data[i] - skin[0]) + Math.abs(data[i + 1] - skin[1]) +
                Math.abs(data[i + 2] - skin[2]);
      if (d < 90) {
        found++;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if (x < rowMin) rowMin = x;
        if (x > rowMax) rowMax = x;
      }
    }
    if (rowMax > rowMin) jawRows[y] = rowMax - rowMin;
  }
  if (found < 40 || maxX <= minX || maxY <= minY) {
    return { face_width: 1, face_length: 1, jaw_width: 1, cheek_full: 1, found: false };
  }
  const faceW = maxX - minX, faceH = maxY - minY;
  const ratio = faceW / faceH;               // ~0.72 — типове
  const faceWidth = clampFace(1 + (ratio - 0.72) * 0.9);
  const faceLength = clampFace(1 + (0.72 - ratio) * 0.7);
  /* Щелепа: ширина шкіри в нижній третині обличчя відносно максимуму. */
  const jawYs = Object.keys(jawRows).map(Number)
    .filter((y) => y > minY + faceH * 0.68 && y < minY + faceH * 0.92);
  const jawW = jawYs.length
    ? jawYs.reduce((s, y) => s + jawRows[y], 0) / jawYs.length : faceW * 0.78;
  const jawRatio = jawW / faceW;             // ~0.78 — типове
  const jawWidth = clampFace(1 + (jawRatio - 0.78) * 0.8);
  return { face_width: faceWidth, face_length: faceLength,
           jaw_width: jawWidth,
           cheek_full: clampFace(1 + (ratio - 0.72) * 0.35), found: true };
};

/* Пропорції з лендмарків MediaPipe (478 точок, нормалізовані 0..1).
 * Індекси: 234/454 — вилиці, 10 — чоло, 152 — підборіддя,
 * 172/397 — кути щелепи. Лендмарки нікуди не записуються. */
const proportionsFromLandmarks = (lm, w = 1, h = 1) => {
  if (![234, 454, 10, 152, 172, 397].every(i =>
    Number.isFinite(lm?.[i]?.x) && Number.isFinite(lm[i].y))) return null;
  const dist = (a, b) => Math.hypot((lm[a].x - lm[b].x) * w, (lm[a].y - lm[b].y) * h);
  const cheekW = dist(234, 454), faceH = dist(10, 152), jawW = dist(172, 397);
  if (!cheekW || !faceH) return null;
  const ratio = cheekW / faceH;              // ~0.78 за лендмарками
  // Estimate cheek curvature in the image plane, independently of overall
  // face width. Project each side onto the cheekbone axis so roll cancels.
  const axisX = (lm[454].x - lm[234].x) * w / cheekW;
  const axisY = (lm[454].y - lm[234].y) * h / cheekW;
  const curve = (top, mid, bottom, side) => {
    if (!Number.isFinite(lm[mid]?.x) || !Number.isFinite(lm[mid]?.y)) return null;
    const x = i => (lm[i].x - lm[top].x) * w;
    const y = i => (lm[i].y - lm[top].y) * h;
    const depth = i => axisX * y(i) - axisY * x(i);
    if (depth(bottom) < faceH * .05) return null;
    const t = depth(mid) / depth(bottom);
    if (t <= 0 || t >= 1) return null;
    const outward = i => side * (axisX * x(i) + axisY * y(i));
    return (outward(mid) - t * outward(bottom)) / cheekW;
  };
  const left = curve(234, 132, 172, -1);
  const right = curve(454, 361, 397, 1);
  // Keep the earlier estimate for sparse or inconsistent contours.
  const fullness = left !== null && right !== null && Math.abs(left - right) < .06
    ? ((left + right) / 2 - .025) * 1.2
    : (ratio - .78) * .35;
  // Compress extremes continuously instead of flattening different faces
  // onto the same slider stop. Keep neutral geometry and the editor limits.
  const morph = delta => 1 + delta / (1 + Math.abs(delta) / 0.15);
  return {
    face_width: morph((ratio - 0.78) * 0.9),
    face_length: morph((0.78 - ratio) * 0.7),
    jaw_width: morph((jawW / cheekW - 0.72) * 0.8),
    cheek_full: morph(fullness),
    found: true,
  };
};

// Keep hair and jaw in view. Trim margins symmetrically near an edge
// so the centre sample still falls on the detected face.
const portraitFrame = (box, w, h) => {
  if (!box) return null;
  const {x, y, width, height} = box;
  if (![x,y,width,height].every(Number.isFinite) || width < 16 || height < 16 ||
      x < 0 || y < 0 || x + width > w || y + height > h) return null;
  const cx = x + width / 2, cy = y + height / 2;
  const dx = Math.min(width, cx, w - cx);
  const dy = Math.min(height * 0.85, cy, h - cy);
  return [cx - dx, cy - dy, dx * 2, dy * 2];
};

/* Повна оцінка з пікселів. palettes: {skin_tone:[hex], hair_color:[hex]}.
 * Повертає лише параметри образу — жодних біометричних даних. */
const appearance = (data, w, h, palettes, aligned = false) => {
  const skin = medianBox(data, w, h, 0.42, 0.58, 0.38, 0.55);
  let hair = medianBox(data, w, h, 0.38, 0.62, 0.04, 0.22);
  if (aligned) {
    // Walk upward from the forehead. Stop at the first contrasting band
    // before a larger patch of background can dominate the sample.
    let previous = medianBox(data, w, h, .42, .58, .26, .31);
    for (let i = 22; i >= 4; i -= 3) {
      const top = i / 100;
      if (!data[(Math.floor(h * top) * w + Math.floor(w / 2)) * 4 + 3]) break;
      const band = medianBox(data, w, h, .42, .58, top, top + .04);
      if (Math.hypot(...band.map((v, k) => v - previous[k])) > 80) {
        // Avoid blended pixels along the forehead boundary. Sample inside
        // the newly detected band, away from its lower edge.
        hair = medianBox(data, w, h, .42, .58, top, top + .02);
        break;
      }
      previous = band;
    }
  }
  const sideL = medianBox(data, w, h, 0.24, 0.36, 0.55, 0.80);
  const sideR = medianBox(data, w, h, 0.64, 0.76, 0.55, 0.80);
  const lum = (c) => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
  const hairLum = lum(hair);
  const sideClose = [sideL, sideR].filter(
    (c) => Math.abs(lum(c) - hairLum) < 45).length;
  let hairStyle = "short";
  // Bright hair alone is not evidence of a shaved head.
  if (hairLum <= 215 && sideClose === 2) hairStyle = "long";
  else if (hairLum <= 215 && sideClose === 1) hairStyle = "ponytail";
  return {
    skin,
    skin_tone: nearestPalette(skin, palettes.skin_tone),
    hair_color: nearestPalette(hair, palettes.hair_color),
    hair_style: hairStyle,
  };
};
const estimateFromPixels = (data, w, h, palettes, landmarks) => {
  const {skin, ...colors} = appearance(data, w, h, palettes);
  const measured = proportionsFromLandmarks(landmarks, w, h);
  const props = measured || proportionsFromSkin(data, w, h, skin);
  return {
    ...colors,
    face_width: props.face_width,
    face_length: props.face_length,
    jaw_width: props.jaw_width,
    cheek_full: props.cheek_full ?? 1,
    face_found: props.found,
    source: measured ? "mediapipe-on-device" : "local-estimator-v2",
  };
};

/* Три варіанти №54: ближче / мʼякше / виразніше. */
const variantParams = (base, strength) => ({
  face_width: clampFace(1 + (base.face_width - 1) * strength),
  face_length: clampFace(1 + (base.face_length - 1) * strength),
  jaw_width: clampFace(1 + (base.jaw_width - 1) * strength),
  cheek_full: clampFace(1 + ((base.cheek_full ?? 1) - 1) * strength),
});

if (typeof module !== "undefined" && module.exports) {
  module.exports = { imageSize, decodeOptions, portraitFrame, estimateFromPixels, proportionsFromLandmarks,
                     variantParams, clampFace };
}

if (typeof WorkerGlobalScope !== "undefined" && self instanceof WorkerGlobalScope)
  self.faceMath = {proportionsFromLandmarks, appearance};

/* ---------- Браузерна частина: екран /photo3d ---------- */
if (typeof document !== "undefined") {
  const root = document.getElementById("photo3d-root");
  if (root) {
    const palettes = JSON.parse(root.dataset.palettes);
    const baseConfig = JSON.parse(root.dataset.config);
    const $ = (id) => document.getElementById(id);
    const status = $("photo3d-status");
    const T = document.documentElement.lang === "uk" ? {
      ownHair: "Повернути зачіску й колір із профілю",
      licenses: "Ліцензії MediaPipe", files: ["Ліцензія", "Сторонні компоненти"],
      undo: "Скасувати зміну", redo: "Повторити зміну",
      restore: "Повернути початкове значення",
      full: "На повний зріст", face: "Обличчя",
      compare: "Показати поточний образ", edit: "Повернутися до змін",
      discard: "Відкинути зміни", previewError: "Не вдалося показати 3D. Параметри можна змінити вручну.",
      consent: "Спершу дайте згоду й підтвердьте, що фото ваше.",
      choose: "Вибрати фото", replace: "Змінити фото", cancel: "Скасувати аналіз",
      offline: "Немає зв’язку. Залиште вкладку відкритою й підтвердьте образ після підключення.",
      online: "Зв’язок відновлено. Перевірте й підтвердьте образ.",
      interrupted: "Аналіз зупинено у фоні. Виберіть фото ще раз.",
      cancelled: "Аналіз скасовано. Можна вибрати інше фото.",
      analyzing: "Аналізуємо на вашому пристрої…",
      done: "Готово. Фото стерто з памʼяті — перевірте й підтвердьте образ.",
      quality: "Виберіть чітке фото анфас при рівномірному освітленні.",
      multiple: "На фото кілька облич. Виберіть фото, де лише ви.",
      notFound: "Обличчя не знайдено. Виберіть інше фото або налаштуйте образ вручну.",
      unchecked: "Не вдалося перевірити, скільки облич на фото. Виберіть фото ще раз або налаштуйте образ вручну.",
      manual: "Налаштувати вручну", manualHint: "Почніть зі збереженого образу. Фото не використовується.",
      loading: "Завантажуємо модель на пристрій…",
      readFailed: "Не вдалося прочитати фото. Спробуйте інше.",
    } : {
      ownHair: "Restore profile hairstyle and color",
      licenses: "MediaPipe licenses", files: ["License", "Third-party notices"],
      undo: "Undo change", redo: "Redo change",
      restore: "Restore initial value",
      full: "Full body", face: "Face",
      compare: "Show current look", edit: "Return to edits",
      discard: "Discard changes", previewError: "3D unavailable. You can adjust the settings manually.",
      consent: "First give consent and confirm the photo is yours.",
      choose: "Choose photo", replace: "Change photo", cancel: "Cancel analysis",
      offline: "Offline. Keep this tab open and confirm your look after reconnecting.",
      online: "Back online. Review and confirm your look.",
      interrupted: "Analysis stopped in the background. Choose the photo again.",
      cancelled: "Analysis cancelled. Choose another photo.",
      analyzing: "Analyzing on your device…",
      done: "Done. The photo is erased from memory — check and confirm your look.",
      quality: "Choose a clear, evenly lit front-facing portrait.",
      multiple: "Several faces detected. Choose a photo of just yourself.",
      notFound: "No face detected. Choose another photo or adjust your look manually.",
      unchecked: "Could not check the number of faces. Choose the photo again or adjust your look manually.",
      manual: "Adjust manually", manualHint: "Start with your saved look. The photo is not used.",
      loading: "Loading the model on this device…",
      readFailed: "Could not read the photo. Try another one.",
    };
    let viewer = null, estimate = null, strength = 1;
    let request = 0, revision = 0, original = false, scheduled = 0;
    let releasePhoto;
    const form = $("photo3d-confirm");
    let confirmationTimer;
    const confirmButton = form.querySelector('[type="submit"]');
    const csrf = form.querySelector('input[name="csrf_token"]');
    const fileInput = $("photo3d-file");
    const choose = document.createElement("button");
    choose.className = "btn btn-primary photo-choose";
    choose.type = "button";
    choose.addEventListener("click", () => fileInput.click());
    const cancel = document.createElement("button");
    cancel.className = "btn btn-secondary photo-cancel";
    cancel.type = "button";
    cancel.textContent = T.cancel;
    const tip = fileInput.closest("label");
    tip.id = "photo3d-tip";
    choose.setAttribute("aria-describedby", tip.id);
    fileInput.hidden = true;
    const manual = document.createElement("button");
    manual.type = "button";
    manual.className = "btn btn-secondary photo-manual";
    manual.textContent = T.manual;
    manual.setAttribute("aria-describedby", status.id);
    tip.after(choose, cancel, manual);
    const licenses = document.createElement("details");
    licenses.className = "photo-licenses";
    const summary = document.createElement("summary");
    summary.textContent = T.licenses;
    licenses.append(summary);
    ["LICENSE", "NOTICE"].forEach((name, i) => {
      const link = document.createElement("a");
      link.download = "face-" + name + ".txt";
      link.href = "/static/" + link.download;
      link.textContent = T.files[i] + " (.txt)";
      licenses.append(link);
    });
    status.after(licenses);
    const consent = [$("photo3d-consent"), $("photo3d-own")];
    const allowed = () => consent.every(input => input.checked);
    const stage = document.createElement("div");
    stage.className = "photo-stage";
    const preview = $("photo3d-preview");
    form.before(stage);
    const warning = document.createElement("p");
    warning.setAttribute("role", "status");
    const compare = document.createElement("button");
    const discard = document.createElement("button");
    for (const button of [compare, discard]) {
      button.type = "button";
      button.className = "btn btn-secondary";
    }
    compare.textContent = T.compare;
    compare.classList.add("photo-compare");
    compare.title = document.documentElement.lang === "uk"
      ? "Утримуйте для швидкого порівняння" : "Hold to compare briefly";
    discard.textContent = T.discard;
    const framing = document.createElement("button");
    framing.type = "button";
    framing.className = "btn btn-secondary";
    let closeUp = true;
    const frame = () => {
      framing.textContent = closeUp ? T.full : T.face;
      if (!viewer) return;
      if (viewer.setZoom) return viewer.setZoom(closeUp ? 3 : 1);
      // Keep older cached bundles usable while the new camera loads.
      const camera = viewer.camera;
      if (closeUp) camera.setViewOffset(720, 840, 240, 0, 240, 280);
      else camera.clearViewOffset();
      camera.updateProjectionMatrix();
    };
    framing.addEventListener("click", () => {
      closeUp = !closeUp;
      frame();
    });
    const controls = document.createElement("div");
    controls.hidden = true;
    controls.append(framing, compare);
    stage.append(preview, warning, controls);
    cancel.before(status);
    form.append(discard);
    const unavailable = () => { warning.textContent = T.previewError; };

    /* Лінивий 3D-перегляд того самого CC0-аватара. */
    const mountPreview = () => {
      const canvas = $("photo3d-preview");
      const s = document.createElement("script");
      const tag = document.querySelector('script[src*="/static/app.js?v="]');
      s.src = "/static/avatar3d.js" + (tag ? "?v=" + tag.src.split("?v=")[1] : "");
      s.onload = () => window.OrysaAvatar3D
        .mountAvatar3D(canvas, { ...baseConfig })
        .then((v) => {
          viewer = v;
          preview.tabIndex = 0;
          controls.hidden = false;
          frame();
          applyToPreview();
        })
        .catch(unavailable);
      s.onerror = unavailable;
      document.head.appendChild(s);
    };

    const currentParams = () => ({
      skin_tone: $("photo3d-skin").value,
      hair_color: $("photo3d-hair-color").value,
      hair_style: $("photo3d-hair-style").value,
      face_width: parseFloat($("photo3d-face-width").value),
      face_length: parseFloat($("photo3d-face-length").value),
      jaw_width: parseFloat($("photo3d-jaw-width").value),
      cheek_full: parseFloat($("photo3d-cheek-full").value),
      /* Статура — лише ручний слайдер: із селфі обличчя її не оцінюємо. */
      build: parseFloat($("photo3d-build").value),
    });

    function updateConfirmation() {
      confirmButton.disabled = !!confirmationTimer || held || original || !estimate || !allowed();
    }
    const applyToPreview = async () => {
      compare.textContent = original ? T.edit : T.compare;
      updateConfirmation();
      if (!viewer) return;
      const id = ++revision;
      const cfg = original || !estimate ? baseConfig : { ...baseConfig, ...currentParams() };
      try {
        await viewer.setConfig(cfg);
        if (id !== revision) return;
        window.OrysaApplyFaceShape?.(viewer, cfg);
        warning.textContent = "";
      } catch {
        if (id === revision) unavailable();
      }
    };

    const percent = new Intl.NumberFormat(document.documentElement.lang || "uk",
      {maximumFractionDigits: 1});
    const adjustments = [...form.querySelectorAll('input[type="range"]')].map(input => {
      const label = input.closest("label");
      const name = label.textContent.trim();
      const row = document.createElement("div");
      row.className = "photo-adjustment";
      const value = document.createElement("span");
      value.className = "photo-value";
      value.setAttribute("aria-hidden", "true");
      const restore = document.createElement("button");
      restore.type = "button";
      restore.textContent = "↶";
      restore.title = T.restore;
      restore.setAttribute("aria-label", T.restore + " · " + name);
      label.before(row);
      label.insertBefore(value, input);
      row.append(label, restore);
      let baseline = input.value;
      const sync = () => {
        value.textContent = percent.format(input.valueAsNumber * 100) + "%";
        input.setAttribute("aria-valuetext", value.textContent);
        restore.disabled = input.value === baseline;
      };
      restore.addEventListener("click", () => {
        input.value = baseline;
        input.focus({preventScroll: true});
        input.dispatchEvent(new Event("input", {bubbles: true}));
        input.dispatchEvent(new Event("change", {bubbles: true}));
      });
      input.addEventListener("input", sync);
      return {input, restore, sync, reset() { baseline = input.value; sync(); }};
    });
    // Keep the original selects as the only submitted fields.
    const palettesUI = ["photo3d-skin", "photo3d-hair-color"].map(id => {
      const select = $(id);
      const label = select.closest("label");
      const group = document.createElement("div");
      group.className = "photo-colors";
      group.setAttribute("role", "group");
      const heading = document.createElement("span");
      heading.id = id + "-heading";
      heading.textContent = label.firstChild.textContent.trim();
      group.setAttribute("aria-labelledby", heading.id);
      const selected = document.createElement("span");
      selected.className = "photo-value";
      const row = document.createElement("div");
      row.className = "photo-swatches";
      group.append(heading, selected, row);
      for (const option of select.options) {
        const button = document.createElement("button");
        button.type = "button";
        button.title = option.text;
        button.setAttribute("aria-label", option.text);
        button.style.setProperty("--tone", option.value);
        button.addEventListener("click", () => {
          select.value = option.value;
          select.dispatchEvent(new Event("input", {bubbles: true}));
          select.dispatchEvent(new Event("change", {bubbles: true}));
        });
        row.append(button);
      }
      label.hidden = true;
      label.after(group);
      return () => {
        selected.textContent = select.selectedOptions[0]?.text || "";
        Array.from(row.children).forEach((button, i) =>
          button.setAttribute("aria-pressed", String(i === select.selectedIndex)));
      };
    });
    const hairStyle = $("photo3d-hair-style");
    const hairColor = $("photo3d-hair-color");
    const restoreHair = document.createElement("button");
    restoreHair.type = "button";
    restoreHair.className = "btn btn-secondary photo-restore-hair";
    restoreHair.textContent = T.ownHair;
    hairStyle.closest("label").after(restoreHair);
    restoreHair.addEventListener("click", () => {
      if (!estimate || !allowed()) return;
      hairColor.value = baseConfig.hair_color;
      hairStyle.value = baseConfig.hair_style;
      // Both fields belong to one undo step.
      hairStyle.dispatchEvent(new Event("input", {bubbles:true}));
      hairStyle.dispatchEvent(new Event("change", {bubbles:true}));
      hairStyle.focus({preventScroll:true});
    });
    const syncVariants = () => {
      restoreHair.disabled = hairColor.value === baseConfig.hair_color &&
        hairStyle.value === baseConfig.hair_style;
      palettesUI.forEach(sync => sync());
      const adjusted = adjustments.some(({input, restore}) =>
        input.name !== "build" && !restore.disabled);
      form.querySelectorAll("[data-photo3d-variant]").forEach(button =>
        button.setAttribute("aria-pressed", String(!adjusted &&
          Number(button.dataset.photo3dVariant) === strength)));
    };

    const setVariant = () => {
      const v = variantParams(estimate, strength);
      $("photo3d-face-width").value = v.face_width.toFixed(3);
      $("photo3d-face-length").value = v.face_length.toFixed(3);
      $("photo3d-jaw-width").value = v.jaw_width.toFixed(3);
      $("photo3d-cheek-full").value = v.cheek_full.toFixed(3);
      for (const adjustment of adjustments) {
        if (adjustment.input.name !== "build") adjustment.reset();
      }
    };

    // Only keep editable parameters in memory, never the source photo or landmarks.
    // Native change commits a range gesture once, regardless of input event count.
    const versions = [];
    const historyLimit = 30;
    let cursor = -1;
    const historyButton = (action, label, path) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "photo-history";
      button.dataset.action = action;
      button.title = label;
      button.setAttribute("aria-label", label);
      button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + path + '"/></svg>';
      stage.append(button);
      return button;
    };
    const undo = historyButton("undo", T.undo, "M9 4 3 10l6 6M3 10h11a7 7 0 0 1 7 7v2");
    const redo = historyButton("redo", T.redo, "m15 4 6 6-6 6m6-6H10a7 7 0 0 0-7 7v2");
    const updateHistory = () => {
      undo.disabled = cursor <= 0 || original;
      redo.disabled = cursor + 1 >= versions.length || original;
    };
    const remember = () => {
      if (!estimate || !allowed()) return;
      const snapshot = JSON.stringify({strength, params:currentParams()});
      if (versions[cursor] === snapshot) return;
      versions.splice(cursor + 1);
      versions.push(snapshot);
      if (versions.length > historyLimit + 1) versions.shift();
      cursor = versions.length - 1;
      updateHistory();
    };
    const step = delta => {
      if (!estimate || !allowed() || original || !versions[cursor + delta]) return;
      const previous = currentParams();
      cursor += delta;
      const saved = JSON.parse(versions[cursor]);
      strength = saved.strength;
      setVariant();
      for (const [name, value] of Object.entries(saved.params)) form.elements[name].value = value;
      adjustments.forEach(adjustment => adjustment.sync());
      closeUp = saved.params.build === previous.build;
      frame();
      syncVariants();
      updateHistory();
      applyToPreview();
    };
    undo.addEventListener("click", () => step(-1));
    redo.addEventListener("click", () => step(1));
    form.addEventListener("change", remember);
    const fillShape = () => {
      setVariant();
      syncVariants();
      original = false;
      remember();
      updateHistory();
      applyToPreview();
    };

    // A short activation toggles comparison. Holding previews the other
    // look only until release, including when the pointer leaves the button.
    let holdTimer, pointer = null, held = false, skipClick = false;
    const toggleLook = () => {
      if (!estimate || !allowed()) return;
      original = !original;
      updateHistory();
      applyToPreview();
    };
    const finishHold = event => {
      if (pointer === null || (event?.pointerId != null && event.pointerId !== pointer)) return;
      clearTimeout(holdTimer);
      pointer = null;
      if (held) {
        held = false;
        toggleLook();
      }
    };
    compare.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0 || pointer !== null) return;
      skipClick = false;
      compare.setPointerCapture(event.pointerId);
      pointer = event.pointerId;
      holdTimer = setTimeout(() => {
        held = skipClick = true;
        toggleLook();
      }, 300);
    });
    for (const type of ["pointerup", "pointercancel", "lostpointercapture"])
      compare.addEventListener(type, finishHold);
    window.addEventListener("blur", finishHold);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) finishHold();
    });
    let abortDetection;
    const resetReview = () => {
      clearTimeout(holdTimer);
      pointer = null;
      held = false;
      clearTimeout(confirmationTimer);
      confirmationTimer = null;
      abortDetection?.();
      abortDetection = null;
      cancel.hidden = true;
      manual.hidden = true;
      cancel.before(status);
      choose.disabled = !allowed();
      choose.textContent = T.choose;
      stage.removeAttribute("aria-busy");
      request++;
      releasePhoto?.();
      cancelAnimationFrame(scheduled);
      scheduled = 0;
      estimate = null;
      versions.length = 0;
      cursor = -1;
      updateHistory();
      original = false;
      strength = 1;
      closeUp = true;
      frame();
      form.reset();
      form.hidden = true;
      adjustments.forEach(adjustment => adjustment.reset());
      root.removeAttribute("data-review");
      form.querySelectorAll("[data-photo3d-variant]").forEach(button =>
        button.setAttribute("aria-pressed", String(button.dataset.photo3dVariant === "1")));
      for (const name of ["consent", "own_photo", "source"]) form.elements[name].value = "";
      fileInput.value = "";
      fileInput.disabled = !allowed();
      status.textContent = "";
      applyToPreview();
    };
    compare.addEventListener("click", event => {
      if (event.detail && skipClick) {
        skipClick = false;
        return;
      }
      toggleLook();
    });
    discard.addEventListener("click", () => {
      resetReview();
      choose.focus();
    });
    cancel.addEventListener("click", () => {
      resetReview();
      status.textContent = T.cancelled;
      choose.focus();
    });
    for (const input of consent) input.addEventListener("change", resetReview);
    // Never serialize the editor itself. New controls, duplicate names and
    // file inputs must not expand the payload sent by a confirmation.
    form.addEventListener("submit", event => event.preventDefault());
    window.addEventListener("online", () => {
      if (estimate && status.textContent === T.offline) status.textContent = T.online;
    });
    confirmButton.addEventListener("click", event => {
      event.preventDefault();
      if (!event.isTrusted || held || confirmationTimer || !allowed() || !estimate || original ||
          document.hidden || form.hidden || !form.reportValidity()) return;
      if (navigator.onLine === false) {
        status.textContent = T.offline;
        status.scrollIntoView({block:"nearest"});
        return;
      }
      const payload = {
        csrf_token:csrf.value, consent:"1", own_photo:"1",
        source:estimate.source, ...currentParams()
      };
      const submission = document.createElement("form");
      submission.method = "post";
      submission.action = "/photo3d";
      submission.hidden = true;
      for (const [name, value] of Object.entries(payload)) {
        const field = document.createElement("input");
        field.type = "hidden";
        field.name = name;
        field.value = String(value);
        submission.append(field);
      }
      document.body.append(submission);
      // Ignore a second tap while the native navigation starts. Restore the
      // button if the browser cancels navigation and keeps this page alive.
      confirmationTimer = setTimeout(() => {
        confirmationTimer = null;
        updateConfirmation();
      }, 2000);
      updateConfirmation();
      try { submission.submit(); }
      finally { submission.remove(); }
    });
    // A phone can freeze the tab without pagehide. Release only in-flight
    // image data. Completed edits have no source pixels and remain editable.
    function interruptAnalysis() {
      if (!stage.hasAttribute("aria-busy")) return;
      resetReview();
      status.textContent = T.interrupted;
    }
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) interruptAnalysis();
    });
    document.addEventListener("freeze", interruptAnalysis);
    window.addEventListener("pagehide", () => {
      consent.forEach(input => { input.checked = false; });
      resetReview();
    });

    // A single confirmed detection is required before using any photo-derived values.
    const detectWithin = async (detect, timeout) => {
      let timer, cancel;
      const controller = new AbortController();
      const fallback = new Promise(resolve => {
        cancel = () => { controller.abort(); resolve(null); };
        abortDetection = cancel;
        timer = setTimeout(cancel, timeout);
      });
      try {
        const startInference = () => {
          if (controller.signal.aborted) return;
          clearTimeout(timer);
          status.textContent = T.analyzing;
          timer = setTimeout(cancel, 5000);
        };
        return await Promise.race([detect(controller.signal, startInference), fallback]);
      } catch {
        return null;
      } finally {
        clearTimeout(timer);
        if (abortDetection === cancel) abortDetection = null;
      }
    };
    let detectorLoad;
    const tryLandmarks = async (canvas, valid) => {
      try {
        if (!window.OrysaFaceLandmarker) {
          detectorLoad ??= Promise.race([
            new Promise((resolve, reject) => {
              const s = document.createElement("script");
              s.src = "/static/vendor/mediapipe-face.js";
              s.onload = resolve; s.onerror = reject;
              document.head.appendChild(s);
            }),
            new Promise((_, reject) =>
              setTimeout(() => reject(new Error("chunk timeout")), 3000)),
          ]);
          await detectorLoad.catch(() => { detectorLoad = null; });
        }
        if (valid() && window.OrysaFaceLandmarker) {
          status.textContent = T.loading;
          return await detectWithin((signal, ready) =>
            window.OrysaFaceLandmarker.detect(canvas, signal, palettes, ready), 12000);
        }
      } catch { /* The native detector or manual controls remain available. */ }
      return null;
    };

    const showReview = (values, message) => {
      estimate = values;
      $("photo3d-skin").value = estimate.skin_tone;
      $("photo3d-hair-color").value = estimate.hair_color;
      $("photo3d-hair-style").value = estimate.hair_style;
      $("photo3d-source").value = estimate.source;
      form.hidden = false;
      root.dataset.review = "true";
      fillShape();
      stage.after(status);
      status.textContent = message;
      stage.scrollIntoView({block: "start", behavior:
        matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
    };
    manual.addEventListener("click", () => {
      if (manual.hidden || !allowed() || document.hidden) return;
      // Clear stale values and timers before reading the saved form defaults.
      resetReview();
      showReview({...currentParams(), source:"manual"}, T.manualHint);
      choose.textContent = T.replace;
      compare.focus({preventScroll:true});
    });

    const analyze = async (file) => {
      resetReview();
      if (!allowed()) {
        status.textContent = T.consent;
        return;
      }
      if (document.hidden) {
        status.textContent = T.interrupted;
        return;
      }
      const id = request;
      const valid = () => id === request && allowed();
      cancel.hidden = false;
      choose.textContent = T.replace;
      stage.setAttribute("aria-busy", "true");
      status.textContent = T.analyzing;
      let bitmap, canvas;
      try {
        if (!file.size || file.size > 20 * 1024 * 1024) throw Error();
        const options = await decodeOptions(file);
        if (!valid()) return;
        bitmap = await createImageBitmap(file, options);
        file = null;
        if (!valid()) return;
        releasePhoto = () => {
          if (canvas) canvas.width = canvas.height = 0;
          bitmap?.close();
          bitmap = null;
          releasePhoto = null;
        };
        if (bitmap.width * bitmap.height > maxPixels) throw Error();
        const scale = Math.min(1, 512 / Math.max(bitmap.width, bitmap.height));
        let w = Math.max(1, Math.round(bitmap.width * scale));
        let h = Math.max(1, Math.round(bitmap.height * scale));
        canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(bitmap, 0, 0, w, h);
        bitmap.close();
        bitmap = null;
        const result = await tryLandmarks(canvas, valid);
        if (!valid()) return;
        if (result?.state === "multiple" || result?.state === "quality") {
          status.textContent = T[result.state];
          return;
        }
        if (result?.state === "single" && result.estimate) {
          showReview(result.estimate, T.done);
          return;
        }
        // A failed detector never authorizes estimating from the entire scene.
        // An independent native detector may authorize a valid single-face crop.
        if (!result && typeof window.FaceDetector === "function") {
          const faces = await detectWithin(() =>
            new window.FaceDetector({maxDetectedFaces: 2}).detect(canvas), 1500);
          if (!valid()) return;
          if (faces?.length > 1) {
            status.textContent = T.multiple;
            return;
          }
          const frame = faces?.length === 1 && portraitFrame(faces[0]?.boundingBox, w, h);
          if (frame) {
            const [x, y, width, height] = frame;
            w = Math.round(width);
            h = Math.round(height);
            ctx.drawImage(canvas, x, y, width, height, 0, 0, w, h);
            const pixels = ctx.getImageData(0, 0, w, h).data;
            try { showReview(estimateFromPixels(pixels, w, h, palettes), T.done); }
            finally { pixels.fill(0); }
            return;
          }
        }
        status.textContent = result?.state === "none" ? T.notFound : T.unchecked;
        manual.hidden = false;
      } catch {
        if (valid()) status.textContent = T.readFailed;
      } finally {
        if (id === request) {
          releasePhoto?.();
          stage.removeAttribute("aria-busy");
          cancel.hidden = true;
          choose.textContent = estimate ? T.replace : T.choose;
        } else bitmap?.close();
      }
    };

    $("photo3d-file").addEventListener("change", (e) => {
      if (e.target.files && e.target.files[0]) analyze(e.target.files[0]);
    });
    document.querySelectorAll("[data-photo3d-variant]").forEach((btn) => {
      btn.addEventListener("click", () => {
        strength = parseFloat(btn.dataset.photo3dVariant);
        if (estimate) fillShape();
      });
    });
    ["photo3d-skin", "photo3d-hair-color", "photo3d-hair-style",
     "photo3d-face-width", "photo3d-face-length", "photo3d-jaw-width", "photo3d-cheek-full", "photo3d-build"]
      .forEach((id) => $(id).addEventListener("input", () => {
        original = false;
        updateHistory();
        if (id === "photo3d-build" && closeUp) {
          closeUp = false;
          frame();
        }
        syncVariants();
        // Coalesce repeated slider events before rebuilding the 3D geometry.
        if (!scheduled) scheduled = requestAnimationFrame(() => {
          scheduled = 0;
          applyToPreview();
        });
      }));
    resetReview();
    mountPreview();
  }
}
})();
