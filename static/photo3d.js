/* Фото → 3D-образ: обробка ЛИШЕ на пристрої (висновок помічника №54).
 *
 * Фото не надсилається на сервер і не зберігається: пікселі читаються
 * в памʼять canvas, після оцінки canvas і bitmap одразу очищаються.
 * На сервер ідуть тільки параметри образу, які людина бачить і
 * підтверджує вручну (тон, волосся, пропорції обличчя).
 *
 * Якщо поруч лежить локальний чанк MediaPipe Face Landmarker
 * (/static/mediapipe-face.js, без CDN), пропорції рахуються з
 * 478 лендмарків; лендмарки теж не зберігаються й не надсилаються.
 * Без чанка працює власна оцінка пропорцій за областю шкіри.
 */
(function () {
"use strict";

const clampFace = (v) => Math.min(1.15, Math.max(0.85, v));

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
  return {
    face_width: clampFace(1 + (ratio - 0.78) * 0.9),
    face_length: clampFace(1 + (0.78 - ratio) * 0.7),
    jaw_width: clampFace(1 + (jawW / cheekW - 0.72) * 0.8),
    cheek_full: clampFace(1 + (ratio - 0.78) * 0.35),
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
const estimateFromPixels = (data, w, h, palettes, landmarks) => {
  const skin = medianBox(data, w, h, 0.42, 0.58, 0.38, 0.55);
  const hair = medianBox(data, w, h, 0.38, 0.62, 0.04, 0.22);
  const sideL = medianBox(data, w, h, 0.24, 0.36, 0.55, 0.80);
  const sideR = medianBox(data, w, h, 0.64, 0.76, 0.55, 0.80);
  const lum = (c) => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
  const hairLum = lum(hair);
  const sideClose = [sideL, sideR].filter(
    (c) => Math.abs(lum(c) - hairLum) < 45).length;
  let hairStyle = "short";
  if (hairLum > 215) hairStyle = "bald";
  else if (sideClose === 2) hairStyle = "long";
  else if (sideClose === 1) hairStyle = "ponytail";
  const measured = proportionsFromLandmarks(landmarks, w, h);
  const props = measured ||
    proportionsFromSkin(data, w, h, skin);
  return {
    skin_tone: nearestPalette(skin, palettes.skin_tone),
    hair_color: nearestPalette(hair, palettes.hair_color),
    hair_style: hairStyle,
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
  module.exports = { portraitFrame, estimateFromPixels, proportionsFromLandmarks,
                     variantParams, clampFace };
}

/* ---------- Браузерна частина: екран /photo3d ---------- */
if (typeof document !== "undefined") {
  const root = document.getElementById("photo3d-root");
  if (root) {
    const palettes = JSON.parse(root.dataset.palettes);
    const baseConfig = JSON.parse(root.dataset.config);
    const $ = (id) => document.getElementById(id);
    const status = $("photo3d-status");
    const T = document.documentElement.lang === "uk" ? {
      undo: "Скасувати зміну", redo: "Повторити зміну",
      restore: "Повернути початкове значення",
      angles: "Ракурс аватара", front: "Анфас", quarter: "Три чверті", side: "Профіль",
      privacy: "Фото залишається на пристрої", current: "Мій образ", draft: "Новий образ",
      full: "На повний зріст", face: "Обличчя",
      compare: "Показати поточний образ", edit: "Повернутися до змін",
      discard: "Відкинути зміни", previewError: "Не вдалося показати 3D. Параметри можна змінити вручну.",
      consent: "Спершу дайте згоду й підтвердьте, що фото ваше.",
      choose: "Вибрати фото", replace: "Змінити фото", cancel: "Скасувати аналіз",
      cancelled: "Аналіз скасовано. Можна вибрати інше фото.",
      analyzing: "Аналізуємо на вашому пристрої…",
      done: "Готово. Фото стерто з памʼяті — перевірте й підтвердьте образ.",
      multiple: "На фото кілька облич. Виберіть фото, де лише ви.",
      notFound: "Обличчя впевнено не знайдено: підберіть параметри вручну нижче.",
      readFailed: "Не вдалося прочитати фото. Спробуйте інше.",
    } : {
      undo: "Undo change", redo: "Redo change",
      restore: "Restore initial value",
      angles: "Avatar angle", front: "Front", quarter: "Three-quarter", side: "Profile",
      privacy: "Your photo stays on this device", current: "Saved look", draft: "Preview",
      full: "Full body", face: "Face",
      compare: "Show current look", edit: "Return to edits",
      discard: "Discard changes", previewError: "3D unavailable. You can adjust the settings manually.",
      consent: "First give consent and confirm the photo is yours.",
      choose: "Choose photo", replace: "Change photo", cancel: "Cancel analysis",
      cancelled: "Analysis cancelled. Choose another photo.",
      analyzing: "Analyzing on your device…",
      done: "Done. The photo is erased from memory — check and confirm your look.",
      multiple: "Several faces detected. Choose a photo of just yourself.",
      notFound: "No face found with confidence: adjust the parameters manually below.",
      readFailed: "Could not read the photo. Try another one.",
    };
    let viewer = null, estimate = null, strength = 1;
    let request = 0, revision = 0, original = false, scheduled = 0;
    let releasePhoto;
    const form = $("photo3d-confirm");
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
    tip.after(choose, cancel);
    const consent = [$("photo3d-consent"), $("photo3d-own")];
    const allowed = () => consent.every(input => input.checked);
    const stage = document.createElement("div");
    stage.className = "photo-stage";
    const preview = $("photo3d-preview");
    // Keep the full privacy notice available before both consent controls.
    const notice = root.querySelector(":scope > p");
    const rules = root.querySelector(":scope > ul");
    const intro = fileInput.closest(".form");
    const privacy = document.createElement("details");
    privacy.className = "photo-privacy";
    const privacySummary = document.createElement("summary");
    privacySummary.textContent = T.privacy;
    privacy.append(privacySummary);
    intro.before(stage, privacy);
    if (notice) privacy.append(notice);
    if (rules) privacy.append(rules);
    preview.setAttribute("data-avatar-editor", "");
    const angles = document.createElement("div");
    angles.hidden = true;
    angles.className = "photo-angles";
    angles.setAttribute("role", "group");
    angles.setAttribute("aria-label", T.angles);
    const markAngle = active => {
      for (const button of angles.children) {
        button.setAttribute("aria-pressed", String(button === active));
      }
    };
    for (const [degrees, label] of [[0, T.front], [-45, T.quarter], [-90, T.side]]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.setAttribute("aria-controls", preview.id);
      button.addEventListener("click", () => {
        viewer.setViewAngle(degrees);
        markAngle(button);
      });
      angles.append(button);
    }
    preview.addEventListener("avatarfreeturn", () => markAngle(null));
    const caption = document.createElement("span");
    caption.className = "photo-caption";
    const warning = document.createElement("p");
    warning.setAttribute("role", "status");
    const compare = document.createElement("button");
    const discard = document.createElement("button");
    for (const button of [compare, discard]) {
      button.type = "button";
      button.className = "btn btn-secondary";
    }
    compare.textContent = T.compare;
    discard.textContent = T.discard;
    const framing = document.createElement("button");
    framing.type = "button";
    framing.className = "btn btn-secondary";
    let closeUp = true;
    const frame = () => {
      framing.textContent = closeUp ? T.full : T.face;
      if (!viewer) return;
      if (viewer.setZoom) {
        // Keep the eyes centred and use more of the available portrait area.
        viewer.camera.zoom = closeUp ? 1.38 : 1;
        viewer.camera.updateProjectionMatrix();
        return viewer.setZoom(closeUp ? 3 : 1);
      }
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
    controls.className = "photo-tools";
    stage.append(preview, caption, warning, angles, controls);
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
          if (viewer.setViewAngle) {
            viewer.setViewAngle(0);
            markAngle(angles.firstElementChild);
            angles.hidden = false;
          }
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

    const applyToPreview = async () => {
      caption.textContent = original || !estimate ? T.current : T.draft;
      compare.textContent = original ? T.edit : T.compare;
      form.querySelector('[type="submit"]').disabled = original || !estimate || !allowed();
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
    const syncVariants = () => {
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

    let abortDetection;
    const resetReview = () => {
      abortDetection?.();
      abortDetection = null;
      cancel.hidden = true;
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
      if (stage.nextElementSibling !== privacy) privacy.before(stage);
      form.querySelectorAll("[data-photo3d-variant]").forEach(button =>
        button.setAttribute("aria-pressed", String(button.dataset.photo3dVariant === "1")));
      for (const name of ["consent", "own_photo", "source"]) form.elements[name].value = "";
      fileInput.value = "";
      fileInput.disabled = !allowed();
      status.textContent = "";
      applyToPreview();
    };
    compare.addEventListener("click", () => {
      original = !original;
      updateHistory();
      applyToPreview();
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
    form.addEventListener("submit", event => {
      if (!allowed() || !estimate || original) {
        event.preventDefault();
        return;
      }
      form.elements.consent.value = "1";
      form.elements.own_photo.value = "1";
    });
    window.addEventListener("pagehide", () => {
      consent.forEach(input => { input.checked = false; });
      resetReview();
    });

    /* Опційний локальний чанк MediaPipe — без CDN. Немає файла —
       тихо працює власна оцінка пропорцій. */
    const detectWithin = async (detect, timeout) => {
      let timer, cancel;
      const fallback = new Promise(resolve => {
        cancel = () => resolve(null);
        abortDetection = cancel;
        timer = setTimeout(cancel, timeout);
      });
      try {
        return await Promise.race([detect(), fallback]);
      } catch (error) {
        // A positive multi-face result must not become a pixel estimate.
        if (error?.message === "many") throw error;
        return null;
      } finally {
        clearTimeout(timer);
        if (abortDetection === cancel) abortDetection = null;
      }
    };
    let detectorLoad;
    const tryLandmarks = async (bitmap, valid) => {
      try {
        if (!window.OrysaFaceLandmarker) {
          detectorLoad ??= Promise.race([
            new Promise((resolve, reject) => {
              const s = document.createElement("script");
              s.src = "/static/mediapipe-face.js";
              s.onload = resolve; s.onerror = reject;
              document.head.appendChild(s);
            }),
            new Promise((_, reject) =>
              setTimeout(() => reject(new Error("chunk timeout")), 3000)),
          ]);
          await detectorLoad;
        }
        const api = window.OrysaFaceLandmarker;
        if (valid() && api) {
          // Release only this upload's session, never a detector shared by other features.
          const session = api.createSession?.();
          const detector = session ?? api;
          try {
            return await detectWithin(() => detector.detect(bitmap), 24000);
          } finally {
            session?.close();
          }
        }
      } catch (error) {
        if (error?.message === "many") throw error;
        // Allow a future file selection to retry a failed script load.
        detectorLoad = null;
      }
      return null;
    };

    const analyze = async (file) => {
      resetReview();
      if (!allowed()) {
        status.textContent = T.consent;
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
        bitmap = await createImageBitmap(file);
        if (!valid()) return;
        releasePhoto = () => {
          if (canvas) canvas.width = canvas.height = 0;
          bitmap?.close();
          bitmap = null;
          releasePhoto = null;
        };
        const scale = Math.min(1, 512 / Math.max(bitmap.width, bitmap.height));
        let w = Math.max(1, Math.round(bitmap.width * scale));
        let h = Math.max(1, Math.round(bitmap.height * scale));
        canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(bitmap, 0, 0, w, h);
        const landmarks = await tryLandmarks(bitmap, valid);
        if (!valid()) return;
        // Native Shape Detection is optional. Use only the downscaled
        // canvas and never apply full-image landmarks to a cropped photo.
        if (!proportionsFromLandmarks(landmarks, w, h) && typeof window.FaceDetector === "function") {
          const faces = await detectWithin(() =>
            new window.FaceDetector({maxDetectedFaces: 2}).detect(canvas), 1500);
          if (!valid()) return;
          if (faces?.length > 1) {
            status.textContent = T.multiple;
            return;
          }
          const frame = portraitFrame(faces?.[0]?.boundingBox, w, h);
          if (frame) {
            const [x, y, width, height] = frame;
            const sx = bitmap.width / w, sy = bitmap.height / h;
            canvas.width = w = Math.round(width);
            canvas.height = h = Math.round(height);
            ctx.drawImage(bitmap, x * sx, y * sy, width * sx, height * sy, 0, 0, w, h);
          }
        }
        const pixels = ctx.getImageData(0, 0, w, h).data;
        estimate = estimateFromPixels(pixels, w, h, palettes, landmarks);
        $("photo3d-skin").value = estimate.skin_tone;
        $("photo3d-hair-color").value = estimate.hair_color;
        $("photo3d-hair-style").value = estimate.hair_style;
        $("photo3d-source").value = estimate.source;
        form.hidden = false;
        form.before(stage);
        root.dataset.review = "true";
        fillShape();
        stage.after(status);
        status.textContent = estimate.face_found ? T.done : T.notFound;
        stage.scrollIntoView({block: "start", behavior:
          matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"});
      } catch (error) {
        if (valid()) status.textContent = error?.message === "many" ? T.multiple : T.readFailed;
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
