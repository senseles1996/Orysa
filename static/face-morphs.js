/* Deform the two CC0 MakeHuman meshes in bind space, before skinning.
 * Coordinates in metres, measured on the shipped GLBs. No image or landmark
 * frame is needed. The five editor settings keep their existing ranges. */
"use strict";

const clampMorph = (v) => Math.min(1.15, Math.max(0.85, Number(v) || 1));
const clampBuild = (v) => Math.min(1.1, Math.max(0.9, Number(v) || 1));
const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const band = (y, lo, hi, edge) =>
  smooth(lo - edge, lo + edge, y) * (1 - smooth(hi - edge, hi + edge, y));

const faceFrames = {
  female: { chin: 1.39078, eyes: 1.49221, front: .12373 },
  male:   { chin: 1.49508, eyes: 1.61144, front: .13908 },
};

/* The neutral body already includes its shape. Hair and garments instead
 * share a neutral mesh with relative gender targets, added by Three at draw
 * time. Evaluate the mask at the fitted vertex, add ONLY the extra delta. */
const deformHeadPositions = (orig, params, part = "Skin", fit = null) => {
  const fw = clampMorph(params.face_width) - 1;
  const fl = clampMorph(params.face_length) - 1;
  const jaw = clampMorph(params.jaw_width) - 1;
  const cheek = clampMorph(params.cheek_full) - 1;
  const build = clampBuild(params.build) - 1;
  const out = new Float32Array(orig);
  if (!(fw || fl || jaw || cheek || build)) return out;
  const frame = params.body === "male" ? faceFrames.male : faceFrames.female;
  const height = frame.eyes - frame.chin;
  const head = !/^cloth|^shoe/i.test(part);
  const skin = /^skin$/i.test(part);
  const jawPart = skin || /^(teeth|tongue|hair)/i.test(part);
  const headChanged = head && (fw || fl || (jawPart && jaw) || (skin && cheek));
  const delta = fit?.array;
  const weight = fit?.weight || 0;
  for (let i = 0; i < orig.length; i += 3) {
    const x = orig[i] + (delta ? delta[i] * weight : 0);
    const y = orig[i + 1] + (delta ? delta[i + 1] * weight : 0);
    const z = orig[i + 2] + (delta ? delta[i + 2] * weight : 0);
    if (build && y > .76 && y < 1.30) {
      const torso = build * band(y, .82, 1.24, .05);
      out[i] += x * torso;
      out[i + 2] += z * torso * .8;
    }
    if (!headChanged || y <= frame.chin - .30 * height || Math.abs(x) >= .12) continue;

    // 0 at the chin, 1 at the eyes. Taper before the neck and shoulders.
    const h = (y - frame.chin) / height;
    const side = Math.abs(x);
    const mask = smooth(-.30, .12, h) * (1 - smooth(.088, .12, side)) *
      smooth(-.15, .05, h + .15 * smooth(-.065, -.032, z - frame.front));
    const anterior = z - frame.front;
    const jawW = jawPart ? mask * (1 - smooth(.28, .84, h)) *
      smooth(-.112, -.062, anterior) * smooth(.009, .035, side) : 0;
    const widthW = mask * smooth(.24, .88, h) * (1 - smooth(1.73, 2.32, h));
    // The cheek bulge is confined to the front of each cheek. Exclude the
    // lips, nose bridge, orbit, eye meshes, hair and back of the skull.
    const cheekFullW = skin ? mask * smooth(.22, .55, h) * (1 - smooth(.70, .959, h)) *
      smooth(.013, .033, side) * (1 - smooth(.057, .081, side)) *
      smooth(-.064, -.015, anterior) * (1 - smooth(.77, .91, h) * (1 - smooth(.038, .05, side))) : 0;
    out[i] += x * (fw * widthW + .90 * jaw * jawW + .40 * cheek * cheekFullW);
    out[i + 1] += (y - frame.chin + .016) * fl * mask;
    out[i + 2] += (anterior + .064) * fw * widthW * .50 + cheek * cheekFullW * .035;
  }
  return out;
};

const deformBodyPositions = (orig, params) => deformHeadPositions(orig, { build: params?.build });

if (typeof module !== "undefined" && module.exports) {
  module.exports = { deformHeadPositions, deformBodyPositions, clampMorph, clampBuild };
}

if (typeof window !== "undefined") {
  const originalMesh = new WeakMap();
  window.OrysaApplyFaceShape = (viewer, cfg) => {
    if (!viewer?.group || !cfg) return;
    const values = [cfg.face_width, cfg.face_length, cfg.jaw_width, cfg.cheek_full].map(clampMorph);
    const build = clampBuild(cfg.build);
    const neutral = values.every(value => value === 1) && build === 1;
    const shapeKey = [cfg.body, ...values, build].join("/");
    viewer.group.traverse((o) => {
      const geo = o.geometry;
      const pos = geo?.attributes?.position;
      if (!pos) return;
      let base = originalMesh.get(geo);
      if (neutral && !base) return;  // Preserve artist normals on untouched meshes.
      if (base?.skip) return;
      if (!base) {
        geo.computeBoundingBox();
        if (!geo.boundingBox || geo.boundingBox.max.y < .75) {
          originalMesh.set(geo, {skip:true});
          return;
        }
        base = {xyz:pos.array.slice(), normals:geo.attributes.normal?.array.slice()};
        originalMesh.set(geo, base);
      }
      const target = cfg.body === "male" ? "gender_male" : "gender_female";
      const index = o.morphTargetDictionary?.[target];
      const weight = o.morphTargetInfluences?.[index] || 0;
      const array = geo.morphTargetsRelative && geo.morphAttributes?.position?.[index]?.array;
      const fit = weight && array?.length === base.xyz.length ? {array, weight} : null;
      const part = o.material?.name || "Skin";
      const key = [shapeKey, part, fit?.weight || 0].join("/");
      if (base.key === key) return;
      const next = neutral ? base.xyz : deformHeadPositions(base.xyz, cfg, part, fit);
      let dirty = false, altered = false;
      for (let i = 0; i < next.length; ++i) {
        if (pos.array[i] !== next[i]) dirty = true;
        if (base.xyz[i] !== next[i]) altered = true;
        if (dirty && altered) break;
      }
      base.key = key;
      if (!dirty) return;
      pos.array.set(next);
      pos.needsUpdate = true;
      if (altered || !base.normals) geo.computeVertexNormals();
      if (base.normals) {
        // Do not replace the original shading outside the edited area.
        const normal = geo.attributes.normal;
        if (!altered) normal.array.set(base.normals);
        else for (let i = 0; i < next.length; i += 3) {
          if (next[i] === base.xyz[i] && next[i+1] === base.xyz[i+1] && next[i+2] === base.xyz[i+2]) {
            normal.array[i] = base.normals[i];
            normal.array[i+1] = base.normals[i+1];
            normal.array[i+2] = base.normals[i+2];
          }
        }
        normal.needsUpdate = true;
      }
      geo.computeBoundingBox();
      geo.computeBoundingSphere();
    });
    viewer.syncHeadwear?.();
  };
}
