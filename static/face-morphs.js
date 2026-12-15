/* Морфи голови CC0-аватара за параметрами образу (фото→3D, №54).
 *
 * Замість грубого масштабу кістки head деформуємо вершини за смугами
 * висоти bind-пози (тіло MakeHuman: зріст ~1.6, очі ~1.49, зуби
 * 1.40–1.45, підборіддя ~1.36):
 *  - face_width  — ширина на рівні вилиць/очей,
 *  - jaw_width   — ширина на рівні щелепи/підборіддя,
 *  - face_length — довжина обличчя від підборіддя вгору.
 * Ваги смуг гладкі (smoothstep), шия й плечі не рухаються, волосся й
 * аксесуари деформуються разом із головою. Оригінальні позиції
 * зберігаються в geometry.userData, тож повторні виклики ідемпотентні
 * й оборотні (параметри 1/1/1 повертають вихідну голову).
 * Жодних біометричних даних: лише три числа 0.85–1.15 з конфігу образу.
 */
"use strict";

const clampMorph = (v) => Math.min(1.15, Math.max(0.85, Number(v) || 1));
const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
/* Смуга [lo,hi] із мʼякими краями edge. */
const band = (y, lo, hi, edge) =>
  smooth(lo - edge, lo + edge, y) * (1 - smooth(hi - edge, hi + edge, y));

/* Чиста деформація масиву позицій (x,y,z)*. Повертає новий Float32Array. */
const deformHeadPositions = (orig, params) => {
  const fw = clampMorph(params.face_width);
  const fl = clampMorph(params.face_length);
  const jaw = clampMorph(params.jaw_width);
  const cheek = clampMorph(params.cheek_full);
  const out = new Float32Array(orig);
  if (fw === 1 && fl === 1 && jaw === 1 && cheek === 1) return out;
  for (let i = 0; i < orig.length; i += 3) {
    const x = orig[i], y = orig[i + 1], z = orig[i + 2];
    if (y < 1.28) continue;               // шия й нижче — нерухомі
    const cheekW = band(y, 1.44, 1.62, 0.05);
    const jawW = band(y, 1.30, 1.46, 0.045);
    const headW = smooth(1.30, 1.40, y);  // загальна вага голови
    const xScale = 1 + (fw - 1) * cheekW + (jaw - 1) * jawW * 0.9;
    out[i] = x * xScale;
    /* Довжина: розтяг від підборіддя (1.36) вгору, маківка рухається
       найсильніше, очі — помірно, підборіддя стоїть. */
    out[i + 1] = y + (y - 1.36) * (fl - 1) * headW;
    /* Глибина черепа трохи слідує за шириною вилиць. */
    out[i + 2] = 0.06 + (z - 0.06) * (1 + (fw - 1) * cheekW * 0.5);
    /* Повнота щік: власна смуга 1.40–1.56 — щоки рухаються вперед
       (+z) і трохи вшир, не чіпаючи щелепу й очі. */
    const cheekFullW = band(y, 1.40, 1.56, 0.05);
    out[i] = out[i] * (1 + (cheek - 1) * cheekFullW * 0.4);
    out[i + 2] += (cheek - 1) * cheekFullW * 0.035;
  }
  return out;
};

if (typeof module !== "undefined" && module.exports) {
  module.exports = { deformHeadPositions, clampMorph };
}

if (typeof window !== "undefined") {
  window.OrysaApplyFaceShape = (viewer, cfg) => {
    if (!viewer || !viewer.group || !cfg) return;
    const key = [cfg.face_width, cfg.face_length, cfg.jaw_width, cfg.cheek_full]
      .map((v) => clampMorph(v).toFixed(3)).join("/");
    viewer.group.traverse((o) => {
      const geo = o.geometry;
      if (!geo || !geo.attributes || !geo.attributes.position) return;
      const pos = geo.attributes.position;
      if (!geo.userData.orysaOrig) {
        /* Лише меші голови/волосся/аксесуарів: верх вище очей і
           компактна ширина (тіло теж підходить — його голова
           деформується, решта за y<1.28 нерухома). */
        geo.computeBoundingBox();
        const bb = geo.boundingBox;
        if (!bb || bb.max.y < 1.44) { geo.userData.orysaSkip = true; return; }
        geo.userData.orysaOrig = new Float32Array(pos.array);
      }
      if (geo.userData.orysaSkip || geo.userData.orysaKey === key) return;
      geo.userData.orysaKey = key;
      pos.array.set(deformHeadPositions(geo.userData.orysaOrig, cfg));
      pos.needsUpdate = true;
      geo.computeVertexNormals();
      geo.computeBoundingSphere();
    });
  };
}
