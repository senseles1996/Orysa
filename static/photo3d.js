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
const proportionsFromLandmarks = (lm) => {
  const dist = (a, b) => Math.hypot(lm[a].x - lm[b].x, lm[a].y - lm[b].y);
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
  const props = (landmarks && proportionsFromLandmarks(landmarks)) ||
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
    source: landmarks ? "mediapipe-on-device" : "local-estimator-v2",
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
  module.exports = { estimateFromPixels, proportionsFromLandmarks,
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
      consent: "Спершу дайте згоду й підтвердьте, що фото ваше.",
      analyzing: "Аналізуємо на вашому пристрої…",
      done: "Готово. Фото стерто з памʼяті — перевірте й підтвердьте образ.",
      notFound: "Обличчя впевнено не знайдено: підберіть параметри вручну нижче.",
      readFailed: "Не вдалося прочитати фото. Спробуйте інше.",
    } : {
      consent: "First give consent and confirm the photo is yours.",
      analyzing: "Analyzing on your device…",
      done: "Done. The photo is erased from memory — check and confirm your look.",
      notFound: "No face found with confidence: adjust the parameters manually below.",
      readFailed: "Could not read the photo. Try another one.",
    };
    let viewer = null, estimate = null, strength = 1;

    /* Лінивий 3D-перегляд того самого CC0-аватара. */
    const mountPreview = () => {
      const canvas = $("photo3d-preview");
      const s = document.createElement("script");
      const tag = document.querySelector('script[src*="/static/app.js?v="]');
      s.src = "/static/avatar3d.js" + (tag ? "?v=" + tag.src.split("?v=")[1] : "");
      s.onload = () => window.OrysaAvatar3D
        .mountAvatar3D(canvas, { ...baseConfig })
        .then((v) => { viewer = v; applyToPreview(); })
        .catch(() => {});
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

    const applyToPreview = () => {
      if (!viewer) return;
      const cfg = { ...baseConfig, ...currentParams() };
      viewer.setConfig(cfg);
      if (window.OrysaApplyFaceShape) window.OrysaApplyFaceShape(viewer, cfg);
    };

    const fillConfirm = (est) => {
      const v = variantParams(est, strength);
      $("photo3d-skin").value = est.skin_tone;
      $("photo3d-hair-color").value = est.hair_color;
      $("photo3d-hair-style").value = est.hair_style;
      $("photo3d-face-width").value = v.face_width.toFixed(3);
      $("photo3d-face-length").value = v.face_length.toFixed(3);
      $("photo3d-jaw-width").value = v.jaw_width.toFixed(3);
      $("photo3d-cheek-full").value = v.cheek_full.toFixed(3);
      $("photo3d-source").value = est.source;
      $("photo3d-confirm").hidden = false;
      applyToPreview();
    };

    /* Опційний локальний чанк MediaPipe — без CDN. Немає файла —
       тихо працює власна оцінка пропорцій. */
    const tryLandmarks = async (bitmap) => {
      try {
        if (!window.OrysaFaceLandmarker) {
          await Promise.race([
            new Promise((resolve, reject) => {
              const s = document.createElement("script");
              s.src = "/static/vendor/mediapipe-face.js";
              s.onload = resolve; s.onerror = reject;
              document.head.appendChild(s);
            }),
            new Promise((_, reject) =>
              setTimeout(() => reject(new Error("chunk timeout")), 3000)),
          ]);
        }
        if (window.OrysaFaceLandmarker) {
          return await window.OrysaFaceLandmarker.detect(bitmap);
        }
      } catch (e) { /* чанка немає — власна оцінка */ }
      return null;
    };

    const analyze = async (file) => {
      if (!$("photo3d-consent").checked || !$("photo3d-own").checked) {
        status.textContent = T.consent;
        return;
      }
      status.textContent = T.analyzing;
      let bitmap = null, url = null;
      try {
        bitmap = await createImageBitmap(file);
        const scale = Math.min(1, 512 / bitmap.width);
        const w = Math.max(1, Math.round(bitmap.width * scale));
        const h = Math.max(1, Math.round(bitmap.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        ctx.drawImage(bitmap, 0, 0, w, h);
        const landmarks = await tryLandmarks(bitmap);
        const pixels = ctx.getImageData(0, 0, w, h).data;
        estimate = estimateFromPixels(pixels, w, h, palettes, landmarks);
        /* Фото й лендмарки одразу стираємо з памʼяті. */
        canvas.width = 0; canvas.height = 0;
        if (bitmap.close) bitmap.close();
        bitmap = null;
        fillConfirm(estimate);
        status.textContent = estimate.face_found
          ? T.done
          : T.notFound;
      } catch (e) {
        status.textContent = T.readFailed;
      } finally {
        if (bitmap && bitmap.close) bitmap.close();
        if (url) URL.revokeObjectURL(url);
        $("photo3d-file").value = "";
      }
    };

    $("photo3d-file").addEventListener("change", (e) => {
      if (e.target.files && e.target.files[0]) analyze(e.target.files[0]);
    });
    document.querySelectorAll("[data-photo3d-variant]").forEach((btn) => {
      btn.addEventListener("click", () => {
        strength = parseFloat(btn.dataset.photo3dVariant);
        document.querySelectorAll("[data-photo3d-variant]").forEach((b) =>
          b.setAttribute("aria-pressed", b === btn ? "true" : "false"));
        if (estimate) fillConfirm(estimate);
      });
    });
    ["photo3d-skin", "photo3d-hair-color", "photo3d-hair-style",
     "photo3d-face-width", "photo3d-face-length", "photo3d-jaw-width", "photo3d-cheek-full", "photo3d-build"]
      .forEach((id) => $(id).addEventListener("input", applyToPreview));
    mountPreview();
  }
}
