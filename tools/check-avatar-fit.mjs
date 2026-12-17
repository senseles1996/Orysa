/**
 * Exercise the production morphs on the decoded bind-pose meshes, without a GPU.
 * From a clean repo root with three installed. No generated assets required.
 * NODE_PATH=../localdeps/node_modules node tools/check-avatar-fit.mjs
 * Optional: --baseline ../previous/static/face-morphs.js (a trusted local copy).
 * Baseline failures are reported but only the candidate controls the exit code.
 */
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const { values } = parseArgs({ options: { baseline: { type: 'string' } } });
const require = createRequire(import.meta.url);
const THREE = await import(new URL('./three.module.js', pathToFileURL(require.resolve('three'))));
const decoder = require.resolve('three/examples/jsm/libs/meshopt_decoder.module.js');
const { MeshoptDecoder } = await import(pathToFileURL(decoder));
await MeshoptDecoder.ready;

function loadMorphs(path) {
  // The file exports the pure function in Node and attaches its renderer to window.
  const previous = globalThis.window;
  globalThis.window = {};
  try {
    delete require.cache[require.resolve(path)];
    const { deformHeadPositions } = require(path);
    const apply = globalThis.window.OrysaApplyFaceShape;
    assert.equal(typeof apply, 'function');
    return { deformHeadPositions, apply };
  } finally {
    if (previous === undefined) delete globalThis.window;
    else globalThis.window = previous;
  }
}

function loadBody(body) {
  const file = 'static/models/body-' + body + '.glb';
  const source = new URL('../assets-b64/' + file + '.b64', import.meta.url);
  const raw = Buffer.from(readFileSync(source, 'ascii'), 'base64');
  const decoded = new URL('../' + file, import.meta.url);
  if (existsSync(decoded)) assert(raw.equals(readFileSync(decoded)), 'Stale local model: ' + file);
  assert.equal(raw.toString('ascii', 0, 4), 'glTF');
  const end = 20 + raw.readUInt32LE(12);
  const gltf = JSON.parse(raw.toString('utf8', 20, end));
  const bin = raw.subarray(end + 8);
  function attribute(id, position) {
    const a = gltf.accessors[id];
    const view = gltf.bufferViews[a.bufferView];
    const e = view.extensions.EXT_meshopt_compression;
    assert.equal(a.type, position ? 'VEC3' : 'SCALAR');
    assert.equal(a.componentType, position ? 5126 : 5123);
    assert.equal(e.byteStride, position ? 12 : 2);
    const out = new Uint8Array(view.byteLength);
    const offset = e.byteOffset || 0;
    MeshoptDecoder.decodeGltfBuffer(out, e.count, e.byteStride,
      bin.subarray(offset, offset + e.byteLength), e.mode, e.filter);
    const ArrayType = position ? Float32Array : Uint16Array;
    return new THREE.BufferAttribute(new ArrayType(out.buffer, a.byteOffset || 0,
      a.count * (position ? 3 : 1)), position ? 3 : 1);
  }
  const group = new THREE.Group();
  const parts = new Map();
  for (const mesh of gltf.meshes) {
    for (const p of mesh.primitives) {
      const name = gltf.materials[p.material].name;
      const geometry = new THREE.BufferGeometry();
      const position = attribute(p.attributes.POSITION, true);
      geometry.setAttribute('position', position);
      geometry.setIndex(attribute(p.indices, false));
      geometry.setAttribute('normal', attribute(p.attributes.NORMAL, true));
      const object = new THREE.SkinnedMesh(geometry, new THREE.MeshStandardMaterial({ name }));
      object.name = mesh.name;
      group.add(object);
      parts.set(name, { initial: position.array.slice(), positions: position.array,
        geometry, normals: geometry.attributes.normal.array.slice() });
    }
  }
  return { group, parts };
}

// Fixed anatomical samples in metres, independent of the implementation under test.
// Eyes sit at y=1.4922 and 1.6114 in the two assets. The jaw samples contain
// 71 female and 90 male skin vertices, including vertices duplicated at UV seams.
function zones(body) {
  const dy = body === 'male' ? 0.120 : 0;
  const dz = body === 'male' ? 0.014 : 0;
  return {
    jaw: (x, y, z) => x > .033 && x < .080 && z > .053 + dz && y > 1.385 + dy && y < 1.433 + dy,
    cheek: (x, y, z) => x > .027 && x < .053 && z > .099 + dz && y > 1.445 + dy && y < 1.473 + dy,
    shoulders: (x, y) => x >= .125 && y > 1.21 && y < 1.38 + dy,
    neck: (x, y, z) => x < .080 && z < .060 + dz && y > 1.25 + dy && y < 1.355 + dy,
  };
}

function measure(part, select = () => true) {
  const { initial: orig, positions: after } = part;
  let n = 0, moved = 0, max = 0, total = 0, outward = 0, forward = 0;
  for (let i = 0; i < orig.length; i += 3) {
    if (!select(Math.abs(orig[i]), orig[i + 1], orig[i + 2])) continue;
    const dx = (after[i] - orig[i]) * 1000, dy = (after[i+1] - orig[i+1]) * 1000;
    const dz = (after[i+2] - orig[i+2]) * 1000;
    const mm = Math.hypot(dx, dy, dz);
    n++;
    if (mm > .01) moved++;
    total += mm;
    max = Math.max(max, mm);
    outward += Math.sign(orig[i]) * dx;
    forward += dz;
  }
  assert(n > 0 && Number.isFinite(total), 'Empty sample or invalid positions');
  return { n, moved, max, mean: total/n, outward: outward/n, forward: forward/n };
}

function check(body, { deformHeadPositions, apply }) {
  const viewer = loadBody(body);
  const skin = viewer.parts.get('Skin');
  const failures = [];
  const expect = (ok, message) => { if (!ok) failures.push(body + ' ' + message); };
  const fmt = a => a.moved + '/' + a.n + ' ' + a.mean.toFixed(2) + '/' + a.max.toFixed(2);
  for (const field of ['jaw_width', 'cheek_full']) {
    const cfg = { body, [field]: 1.15 };
    const expected = deformHeadPositions(skin.initial.slice(), cfg);
    apply(viewer, cfg);
    const equal = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
    expect(equal(expected, skin.positions), field + ' differs between renderer and pure function');
    const stats = Object.fromEntries(Object.entries(zones(body)).map(([k, f]) => [k, measure(skin, f)]));
    stats.iris = measure(viewer.parts.get('Iris'));
    const eyeMax = Math.max(...['Eye', 'Iris', 'Cornea'].map(name => measure(viewer.parts.get(name)).max));
    const target = field === 'jaw_width' ? stats.jaw.outward : stats.cheek.forward;
    expect(target > .25, field + ' insufficient mean outward/forward motion');
    expect(stats.neck.moved === 0 && stats.shoulders.moved === 0, field + ' moved neck or shoulders');
    expect(eyeMax <= .01, field + ' moved eyes');
    const mirror = a => a.map((x, i) => i % 3 ? x : -x);
    const reflected = mirror(deformHeadPositions(mirror(skin.initial), cfg));
    expect(reflected.every((v, i) => Math.abs(v - expected[i]) <= 1e-6), field + ' asymmetric deformation');
    apply(viewer, cfg);
    expect(equal(expected, skin.positions), field + ' drift on repeat');
    apply(viewer, { body });
    for (const [name, part] of viewer.parts) {
      expect(equal(part.initial, part.positions), field + ' reset failed on ' + name);
    }
    console.log(body, field, ...Object.entries(stats).map(([k, v]) => k + '=' + fmt(v)),
      'eyeMax=' + eyeMax.toFixed(3));
  }
  // Rebuilding normals can change lighting after reset, even
  // when every vertex has returned to the original bind position.
  const normals = skin.geometry.attributes.normal.array;
  let samples = 0, drift = 0;
  for (let i = 0; i < normals.length; i += 3) {
    if (skin.initial[i + 1] < (body === 'male' ? 1.493 : 1.390)) continue;
    const dot = normals[i] * skin.normals[i] + normals[i+1] * skin.normals[i+1]
      + normals[i+2] * skin.normals[i+2];
    assert(Number.isFinite(dot), 'Invalid restored normal');
    if (dot < Math.cos(Math.PI / 12)) drift++;
    samples++;
  }
  expect(normals.every((v, i) => v === skin.normals[i]), 'reset changed authored normals');
  console.log(body, 'reset head normals >15° from GLB:', drift + '/' + samples);
  return failures;
}

function run(label, path) {
  const morphs = loadMorphs(path);
  console.log(label + ': zone=moved/count mean/max (mm), moved threshold 0.01 mm');
  const failures = ['female', 'male'].flatMap(body => check(body, morphs));
  for (const f of failures) console.log('  ' + label + ': ' + f);
  console.log(label + ': ' + (failures.length ? failures.length + ' failed checks' : 'passed'));
  return failures.length;
}

if (values.baseline) run('baseline', resolve(values.baseline));
if (run('current', fileURLToPath(new URL('../static/face-morphs.js', import.meta.url)))) process.exitCode = 1;
