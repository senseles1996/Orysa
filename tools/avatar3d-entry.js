// Orysa геройський 3D-аватар: реальна людина (MakeHuman CC0) на three.js.
// Лінивий чанк лише на геройських екранах. Частини тіла/одягу міняються
// наживо через setConfig; моделі кешуються, кадр не блокується.
import { eyeLandmarks, fitHeadwear, makeHeadwear } from './headwear.js';
import { speechMorph, spring } from './speech-motion.js';
import { rigPuppy } from './companion.js';
import { fitPockets } from './cargo-pockets.js';
import { setGarmentPrint } from './garment-print.js';
import { fitStudioJacket } from './studio-jacket.js';
import { studioMesh } from './studio-mesh.js';
import * as THREE from 'three';
import { canvasRenderer } from './canvas-renderer.js';

function makeRenderer(canvas) {
  const attributes = {antialias:true,alpha:true,stencil: false,powerPreference:'high-performance'};
  const context = canvas.getContext('webgl2', attributes);
  if (!context) return canvasRenderer(canvas);
  return new THREE.WebGLRenderer({canvas,context,...attributes});
}
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const FILES = {
  body: { female: 'body-female', male: 'body-male' },
  hair: { short: 'hair-short', long: 'hair-long', bun: 'hair-bob',
          mohawk: 'hair-buzz', buzz: 'hair-buzz', ponytail: 'hair-ponytail' },
  top: { tshirt: 'top-tshirt', hoodie: 'top-hoodie', shirt: 'top-shirt',
         sofia_biker: 'top-jacket', sofia_bomber: 'top-jacket',
         sofia_lilac: 'top-jacket', sofia_trench: 'top-jacket',
         jacket: 'top-jacket', sweater: 'top-hoodie', blazer: 'top-jacket',
         orysa_loop: 'top-tshirt', orysa_pulse: 'top-hoodie', orysa_grid: 'top-shirt', orysa_meridian: 'top-orysa-meridian', orysa_strata: 'top-orysa-strata', orysa_luma: 'top-orysa-luma' },
  bottoms: { jeans: 'bottoms-jeans', trousers: 'bottoms-jeans',
             shorts: 'bottoms-shorts', skirt: 'bottoms-skirt',
             cargo: 'bottoms-jeans', orysa_axis: 'bottoms-orysa-axis', orysa_aura: 'bottoms-orysa-aura' },
  shoes: { sneakers: 'shoes', boots: 'shoes-boots', shoes: 'shoes',
           sandals: 'shoes', platform: 'shoes-boots', orysa_flux: 'shoes-orysa-flux' },
};
const SCENES = {
  studio: [0xffe3cf, 0xbcc8ff, 0xff9e7a],
  sunset: [0xffb37a, 0xff7a59, 0x8b6ff0],
  forest: [0xd8ffd8, 0x6fbf8f, 0xffe3cf],
  neon: [0x8b6ff0, 0xff4fa3, 0x4fc3ff],
  space: [0x9fc3ff, 0xff9e7a, 0xffffff],
};

// Only commit to a horizontal turn once the gesture leaves the tap area.
// Keep vertical scroll and browser pinch zoom available on the canvas.
function bindTurn(canvas, signal, begin, move, end) {
  let touch;
  const options = { signal };
  canvas.style.touchAction = 'pan-y pinch-zoom';
  function finish() {
    const active = touch?.active;
    touch = null;
    if (active) end();
  }
  canvas.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0 || touch) return;
    if (canvas.hasPointerCapture && e.isTrusted) canvas.setPointerCapture(e.pointerId);
    touch = { id: e.pointerId, x: e.clientX, y: e.clientY, active: false };
  }, options);
  canvas.addEventListener('pointermove', e => {
    if (touch?.id !== e.pointerId) return;
    const dx = e.clientX - touch.x;
    if (!touch.active) {
      const dy = e.clientY - touch.y;
      if (Math.hypot(dx, dy) <= 7) return;
      if (Math.abs(dx) <= Math.abs(dy)) return finish();
      touch.active = true;
      begin();
    }
    move(dx * 0.012);
    touch.x = e.clientX;
  }, options);
  const release = e => { if (touch?.id === e.pointerId) finish(); };
  canvas.addEventListener('pointerup', release, options);
  canvas.addEventListener('pointercancel', release, options);
  canvas.addEventListener('lostpointercapture', release, options);
  window.addEventListener('blur', finish, options);
}

export async function mountAvatar3D(canvas, opts = {}, jacketSource = null) {
  // Reject corrupt local files before requesting the avatar or allocating WebGL.
  const localJacket = jacketSource && jacketSource !== 'triposr' ? studioMesh(jacketSource) : null;
  let cfg = { body: 'male', hair_style: 'short', top: 'tshirt',
              bottoms: 'jeans', shoes: 'sneakers', accessory: 'none',
              pose: 'idle', scene: 'studio', build: 1, ...opts };
  const posterMode = !!opts.poster;
  const renderer = makeRenderer(canvas);
  const reduced = renderer.cpu || posterMode || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const talking = !reduced && !!canvas.closest('.call-stage');
  const smallScreen = Math.min(innerWidth, innerHeight) < 760
    || navigator.connection?.saveData;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.18;
  // Програмний рендер (SwiftShader/llvmpipe) ламає shadow-sampler:
  // людина ставала невидимою. Там тіні вимикаємо, контактна тінь лишається.
  const glExt = !renderer.cpu && renderer.getContext().getExtension(
    'WEBGL_debug_renderer_info');
  const glName = glExt ? String(renderer.getContext().getParameter(
    glExt.UNMASKED_RENDERER_WEBGL)) : '';
  const softwareGl = renderer.cpu || /swiftshader|llvmpipe|software/i.test(glName);
  renderer.shadowMap.enabled = !softwareGl;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  canvas.dataset.softwareGl = softwareGl ? '1' : '0';
  // Тінь не перераховується щокадру: рух аватара мікроскопічний,
  // оновлення через кадр непомітне, а GPU на телефоні відпочиває.
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

  const scene = new THREE.Scene();
  // Середовище «світанок»: градієнтна equirect-текстура для PBR-відбиттів
  // шкіри, очей і тканини без зовнішніх HDR-файлів.
  const envCanvas = document.createElement('canvas');
  envCanvas.width = 512; envCanvas.height = 256;
  const ectx = envCanvas.getContext('2d');
  const grad = ectx.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0, '#3a2b55'); grad.addColorStop(0.45, '#ff9e7a');
  grad.addColorStop(0.62, '#ffe3cf'); grad.addColorStop(1, '#171321');
  ectx.fillStyle = grad; ectx.fillRect(0, 0, 512, 256);
  // Диск сонця на горизонті: яскрава пляма дає живі відблиски на шкірі,
  // волоссі й очах замість рівномірного «пластикового» середовища.
  const sun = ectx.createRadialGradient(360, 128, 2, 360, 128, 90);
  sun.addColorStop(0, 'rgba(255,244,224,1)');
  sun.addColorStop(0.18, 'rgba(255,190,140,0.85)');
  sun.addColorStop(1, 'rgba(255,158,122,0)');
  ectx.fillStyle = sun; ectx.fillRect(0, 0, 512, 256);
  const envTex = new THREE.CanvasTexture(envCanvas);
  envTex.mapping = THREE.EquirectangularReflectionMapping;
  envTex.colorSpace = THREE.SRGBColorSpace;
  if (!renderer.cpu) {
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromEquirectangular(envTex).texture;
    pmrem.dispose();
  }
  envTex.dispose();
  scene.environmentIntensity = 0.55;

  const face = opts.framing === 'face';
  // Портрет експонуємо «по обличчю»: крупний план шкіри темніший за
  // повний зріст за тієї самої експозиції (people-light P0).
  if (face) renderer.toneMappingExposure = 1.26;
  const camera = new THREE.PerspectiveCamera(face ? 28 : 30, 6 / 7, 0.05, 20);
  if (face) { camera.position.set(0.06, 1.56, 0.98); camera.lookAt(0, 1.5, 0); }
  else { camera.position.set(0, 0.98, 3.45); camera.lookAt(0, 0.88, 0); }
  // Базова позиція камери для легкого паралаксу за поглядом глядача:
  // сцена дихає глибиною, як живе фото, а не плоский рендер.
  const camBase = camera.position.clone();
  const camTarget = new THREE.Vector3(0, face ? 1.5 : 0.88, 0);

  const key = new THREE.DirectionalLight(0xffe3cf, 3.0);
  key.position.set(2.4, 2.35, 2.0); key.castShadow = !softwareGl;
  // Тінь 2048 на десктопі, 1024 на телефоні/Save-Data: різниця на
  // маленькому екрані непомітна, а кадр помітно легший.
  const shadowSize = smallScreen ? 1024 : 2048;
  key.shadow.mapSize.set(shadowSize, shadowSize);
  key.shadow.camera.left = -1; key.shadow.camera.right = 1;
  key.shadow.camera.top = 2.2; key.shadow.camera.bottom = -0.2;
  key.shadow.radius = 8; key.shadow.bias = -0.0003;
  key.shadow.normalBias = 0.015;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0xbcc8ff, 0.75);
  fill.position.set(-2.2, 1.4, 1.8); scene.add(fill);
  const rim = new THREE.DirectionalLight(0xff9e7a, 1.9);
  rim.position.set(-0.8, 2.2, -2.4); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xfff1e6, 0x2a2138, 0.5));
  // Catchlight: маленьке тепле джерело перед обличчям — живий блиск
  // у рогівці, головна ознака «живих» очей на фото.
  const catchlight = new THREE.PointLight(0xfff4e0, face ? 2.9 : 2.2, 4, 2);
  catchlight.position.set(0.48, 1.96, 1.7); scene.add(catchlight);

  const ground = new THREE.Mesh(new THREE.CircleGeometry(0.85, 48),
    new THREE.ShadowMaterial({ opacity: 0.22 }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  scene.add(ground);
  // Контактна тінь під ногами: м'яка радіальна пляма «приземлює» людину
  // навіть коли спрямована тінь слабка або GPU слабкий.
  const blobCanvas = document.createElement('canvas');
  blobCanvas.width = blobCanvas.height = 256;
  const bctx = blobCanvas.getContext('2d');
  const blob = bctx.createRadialGradient(128, 128, 8, 128, 128, 126);
  blob.addColorStop(0, 'rgba(10,6,18,0.55)');
  blob.addColorStop(0.55, 'rgba(10,6,18,0.28)');
  blob.addColorStop(1, 'rgba(10,6,18,0)');
  bctx.fillStyle = blob; bctx.fillRect(0, 0, 256, 256);
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.62),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(blobCanvas),
      transparent: true, depthWrite: false }));
  contact.rotation.x = -Math.PI / 2; contact.position.y = 0.002;
  scene.add(contact);
  // Тепла пляма світанку під ногами: людина стоїть у світлі, а не на
  // порожньому тлі. Радіальний градієнт, адитивне змішування.
  const poolCanvas = document.createElement('canvas');
  poolCanvas.width = poolCanvas.height = 256;
  const pctx = poolCanvas.getContext('2d');
  const poolGrad = pctx.createRadialGradient(128, 128, 6, 128, 128, 126);
  poolGrad.addColorStop(0, 'rgba(255,158,122,0.34)');
  poolGrad.addColorStop(0.55, 'rgba(139,111,240,0.14)');
  poolGrad.addColorStop(1, 'rgba(139,111,240,0)');
  pctx.fillStyle = poolGrad; pctx.fillRect(0, 0, 256, 256);
  const dawnPool = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 1.7),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(poolCanvas),
      transparent: true, depthWrite: false,
      blending: THREE.AdditiveBlending }));
  dawnPool.rotation.x = -Math.PI / 2; dawnPool.position.y = 0.001;
  scene.add(dawnPool);
  // Пил у світанковому повітрі: 110 теплих цяток повільно дрейфують,
  // як на фото проти сонця. Один Points-рендер, майже безкоштовно;
  // reduced-motion — статичні.
  const dustCount = smallScreen ? 55 : 110;
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeed = new Float32Array(dustCount);
  let dustRnd = 424242;
  const drnd = () => (dustRnd = (dustRnd * 1103515245 + 12345)
    & 0x7fffffff) / 0x7fffffff;
  for (let i = 0; i < dustCount; i++) {
    dustPos[i * 3] = (drnd() - 0.5) * 1.9;
    dustPos[i * 3 + 1] = drnd() * 2.0;
    dustPos[i * 3 + 2] = (drnd() - 0.5) * 1.2 + 0.25;
    dustSeed[i] = drnd() * Math.PI * 2;
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position',
    new THREE.BufferAttribute(dustPos, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({
    color: 0xffd9b8, size: 0.008, transparent: true, opacity: 0.5,
    depthWrite: false, blending: THREE.AdditiveBlending,
    sizeAttenuation: true }));
  dust.visible = !face;
  scene.add(dust);

  const group = new THREE.Group(); scene.add(group);
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const base = opts.base || '/static/models/';
  const cache = new Map();
  const load = name => {
    if (!cache.has(name)) {
      const promise = new Promise((res, rej) =>
        loader.load(base + name + '.glb', g => res(g.scene), undefined, rej));
      cache.set(name, promise);
      // Тимчасовий збій мережі не отруює кеш назавжди: наступний
      // вибір тієї самої речі чесно спробує завантажити ще раз.
      promise.catch(() => {
        if (cache.get(name) === promise) cache.delete(name);
      });
    }
    return cache.get(name);
  };

  let fittedTop;
  const current = {};       // slot -> scene
  const slotMats = {};      // slot -> [materials]
  let bones = {}, blinkMeshes = [], baseRot = {}, accessoryGroup = null;
  // Передобчислені списки кісток для щокадрової анімації: без
  // Object.keys+regex на кожен кадр (60 разів/с на телефоні).
  let fingerBones = [], hairBones = [];

  // Процедурна мікродеталь: тайлова normal-мапа з шуму дає шкірі пори,
  // а тканині — переплетення, без зовнішніх текстур і ваги. Генерується
  // один раз на канвасі; застосовується лише де модель не має власної.
  let detailNormal = null, detailRoughness = null;
  function makeDetailNormal() {
    if (detailNormal) return detailNormal;
    const S = 256, c = document.createElement('canvas');
    c.width = c.height = S;
    const ctx = c.getContext('2d');
    const img = ctx.createImageData(S, S);
    const h = new Float32Array(S * S);
    let seed = 1234567;
    const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
    const grid = [];
    for (let i = 0; i < 64 * 64; i++) grid.push(rnd());
    const sample = (x, y) => {
      const gx = (x / S * 64) % 64, gy = (y / S * 64) % 64;
      const x0 = Math.floor(gx), y0 = Math.floor(gy);
      const fx = gx - x0, fy = gy - y0;
      const at = (xx, yy) => grid[((yy + 64) % 64) * 64 + ((xx + 64) % 64)];
      return at(x0, y0) * (1 - fx) * (1 - fy) + at(x0 + 1, y0) * fx * (1 - fy)
        + at(x0, y0 + 1) * (1 - fx) * fy + at(x0 + 1, y0 + 1) * fx * fy;
    };
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++)
      h[y * S + x] = sample(x, y) * 0.7 + sample(x * 2 % S, y * 2 % S) * 0.3;
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const dx = h[y * S + (x + 1) % S] - h[y * S + (x + S - 1) % S];
      const dy = h[((y + 1) % S) * S + x] - h[((y + S - 1) % S) * S + x];
      const i = (y * S + x) * 4, k = 2.2;
      img.data[i] = 128 - dx * 127 * k;
      img.data[i + 1] = 128 - dy * 127 * k;
      img.data[i + 2] = 255; img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    detailNormal = new THREE.CanvasTexture(c);
    detailNormal.wrapS = detailNormal.wrapT = THREE.RepeatWrapping;
    detailNormal.repeat.set(24, 24);
    detailNormal.anisotropy = maxAniso;
    return detailNormal;
  }

  function makeDetailRoughness() {
    if (detailRoughness) return detailRoughness;
    const S = 256, c = document.createElement('canvas');
    c.width = c.height = S;
    const ctx = c.getContext('2d');
    const img = ctx.createImageData(S, S);
    let seed = 987654321;
    const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff)
      / 0x7fffffff;
    const grid = Array.from({ length: 64 * 64 }, rnd);
    const sample = (x, y) => {
      const gx = (x / S * 64) % 64, gy = (y / S * 64) % 64;
      const x0 = Math.floor(gx), y0 = Math.floor(gy);
      const fx = gx - x0, fy = gy - y0;
      const at = (xx, yy) => grid[((yy + 64) % 64) * 64 + ((xx + 64) % 64)];
      return at(x0, y0) * (1 - fx) * (1 - fy) + at(x0 + 1, y0) * fx * (1 - fy)
        + at(x0, y0 + 1) * (1 - fx) * fy + at(x0 + 1, y0 + 1) * fx * fy;
    };
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      // М'яка варіація 0.62–0.92: шкіра й тканина перестають бути
      // рівномірно «пластиковими», але не стають брудними.
      const v = Math.round(158 + sample(x, y) * 76);
      const i = (y * S + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
      img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    detailRoughness = new THREE.CanvasTexture(c);
    detailRoughness.wrapS = detailRoughness.wrapT = THREE.RepeatWrapping;
    detailRoughness.repeat.set(18, 18);
    detailRoughness.anisotropy = maxAniso;
    return detailRoughness;
  }

  // Світанковий контур (fresnel): краї шкіри й волосся ловлять тепле
  // світло, як на фото проти сонця. Без постобробки й зайвої ваги —
  // один рядок у фрагментному шейдері фізичного матеріалу.
  function addDawnRim(p, hex, strength, power) {
    p.onBeforeCompile = shader => {
      shader.uniforms.orysaRimColor = { value: new THREE.Color(hex) };
      shader.uniforms.orysaRimStrength = { value: strength };
      shader.uniforms.orysaRimPower = { value: power };
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>',
          '#include <common>\nuniform vec3 orysaRimColor;\n' +
          'uniform float orysaRimStrength;\nuniform float orysaRimPower;')
        .replace('#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\n' +
          'float orysaFresnel = pow(1.0 - clamp(dot(normalize(normal), ' +
          'normalize(vViewPosition)), 0.0, 1.0), orysaRimPower);\n' +
          'totalEmissiveRadiance += orysaRimColor * orysaFresnel * ' +
          'orysaRimStrength;');
    };
    p.customProgramCacheKey = () => 'orysa-dawn-rim';
    return p;
  }

  function physicalize(mat, slot) {
    if (mat.userData.physical) return mat;
    const p = new THREE.MeshPhysicalMaterial({
      name: mat.name, map: mat.map || null, normalMap: mat.normalMap || null,
      normalScale: mat.normalScale || new THREE.Vector2(1, 1),
      roughnessMap: mat.roughnessMap || null,
      metalnessMap: mat.metalnessMap || null,
      aoMap: mat.aoMap || null, alphaMap: mat.alphaMap || null,
      bumpMap: mat.bumpMap || null, bumpScale: mat.bumpScale || 1,
      emissive: mat.emissive ? mat.emissive.clone() : new THREE.Color(0),
      emissiveMap: mat.emissiveMap || null,
      emissiveIntensity: mat.emissiveIntensity ?? 1,
      vertexColors: !!mat.vertexColors,
      color: mat.color.clone(), roughness: mat.roughness ?? 0.8,
      metalness: 0, transparent: mat.transparent, opacity: mat.opacity,
      alphaTest: mat.alphaTest, side: mat.side, envMapIntensity: 0.65,
    });
    p.userData = { ...mat.userData, physical: true,
                   baseColor: mat.color.clone() };
    for (const tex of [p.map, p.normalMap, p.roughnessMap, p.aoMap,
                       p.alphaMap, p.bumpMap, p.emissiveMap]) {
      if (tex) tex.anisotropy = maxAniso;
    }
    if (mat.name === 'Skin') {
      // Keep glancing highlights subtle and let the skin texture carry the colour.
      p.roughness = 0.68; p.clearcoat = 0.045; p.clearcoatRoughness = 0.55;
      p.specularColor = new THREE.Color(0xffd9c4);
      if (!p.roughnessMap) p.roughnessMap = makeDetailRoughness();
      p.sheen = 0.08; p.sheenColor = new THREE.Color(0xffb08a);
      p.envMapIntensity = 0.5;  // менше пластикового відблиску середовища (people-skin P0)
      p.sheenRoughness = 0.6; p.specularIntensity = 0.55; p.ior = 1.4;
      p.emissiveIntensity = 0;
      if (p.normalScale) p.normalScale.multiplyScalar(1.15);
      if (!p.normalMap) {  // пори шкіри процедурно
        p.normalMap = makeDetailNormal();
        p.normalScale = new THREE.Vector2(0.35, 0.35);
      }
      addDawnRim(p, 0xff9e7a, 0.035, 3.0);
    } else if (/eyebrow|eyelash/i.test(mat.name)) {
      // Брови й вії — не волосся голови: м'якший alphaTest зберігає
      // тонкі волоски, менший блиск не дає «намальованих» дуг.
      p.roughness = 0.65; p.sheen = 0.2; p.sheenRoughness = 0.6;
      p.sheenColor = new THREE.Color(0xffc9a3); p.anisotropy = 0.5;
      p.alphaTest = Math.max(p.alphaTest || 0, 0.18);
      p.transparent = false; p.side = THREE.DoubleSide;
      p.shadowSide = THREE.DoubleSide; p.depthWrite = true;
      p.envMapIntensity = 0.3; p.alphaToCoverage = true;
    } else if (/hair/i.test(mat.name)) {
      p.roughness = 0.62; p.sheen = 0.16; p.sheenRoughness = 0.55;
      p.specularIntensity = 0.35; p.envMapIntensity = 0.25;
      p.sheenColor.copy(mat.color); p.anisotropy = 0.65;
      p.anisotropyRotation = Math.PI / 2; p.alphaHash = false;
      // Легка іридесценція: волосся на світанку переливається, не блищить
      // рівномірно, як пластик.
      p.iridescence = 0.035; p.iridescenceIOR = 1.3;
      // Чистий alphaTest без hash-шуму на лінії волосся.
      p.alphaTest = Math.max(p.alphaTest || 0, 0.32);
      p.transparent = false;
      p.side = THREE.DoubleSide; p.shadowSide = THREE.DoubleSide;
      p.depthWrite = true; p.alphaToCoverage = true;
      if (!p.normalMap) {
        p.normalMap = makeDetailNormal().clone();
        p.normalMap.repeat.set(48, 8);
        p.normalMap.needsUpdate = true;
        p.normalScale = new THREE.Vector2(0.12, 0.12);
      }
      addDawnRim(p, 0xffb37a, 0.012, 2.5);
    } else if (/^cornea$/i.test(mat.name)) {
      p.roughness = 0.03; p.clearcoat = 1; p.clearcoatRoughness = 0.03;
      p.envMapIntensity = 1.6; p.ior = 1.38;
      p.transparent = true; p.depthWrite = false;
      p.specularIntensity = 1;
    } else if (/^iris$/i.test(mat.name)) {
      p.roughness = 0.46; p.clearcoat = 0.08; p.clearcoatRoughness = 0.2;
      p.envMapIntensity = 0.28; p.ior = 1.38; p.specularIntensity = 0.18;
    } else if (/^eye$/i.test(mat.name)) {
      // Склера не дзеркальна: тепла, волога, з м'яким clearcoat.
      p.roughness = 0.18; p.clearcoat = 0.7; p.clearcoatRoughness = 0.16;
      p.envMapIntensity = 0.85; p.ior = 1.38;
      p.sheen = 0.18; p.sheenColor = new THREE.Color(0xffd9c9);
    } else if (/^teeth$/i.test(mat.name)) {
      p.roughness = 0.28; p.clearcoat = 0.35; p.clearcoatRoughness = 0.22;
      p.envMapIntensity = 0.7; p.sheen = 0.2;
      p.sheenColor = new THREE.Color(0xfff2df);
    } else if (/^tongue$/i.test(mat.name)) {
      p.roughness = 0.38; p.clearcoat = 0.55; p.clearcoatRoughness = 0.28;
      p.envMapIntensity = 0.55; p.sheen = 0.3;
      p.sheenColor = new THREE.Color(0xff9d9d);
    } else if (/cloth/i.test(mat.name) || slot !== 'body') {
      p.roughness = 1; p.sheen = 0.25; p.sheenRoughness = 0.65; p.envMapIntensity = 0.35;
      if (!p.roughnessMap) p.roughnessMap = makeDetailRoughness();
      // Відблиск тканини тонується її власним кольором (до білого 55%):
      // чисто білий sheen знебарвлював кольоровий одяг (people-clothing P0).
      p.sheenColor = mat.color.clone().lerp(new THREE.Color(0xffffff), 0.55);
      if (!p.normalMap) {  // переплетення тканини процедурно
        p.normalMap = makeDetailNormal();
        p.normalScale = new THREE.Vector2(0.22, 0.22);
      }
      addDawnRim(p, 0xffc9a3, 0.025, 3.5);
    }
    if (mat.userData.orysaCollection) {
      p.roughness = mat.roughness; p.metalness = mat.metalness;
      if (p.metalness > 0.2) { p.sheen = 0; p.normalMap = mat.normalMap || null; p.roughnessMap = mat.roughnessMap || null; }
    }
    return p;
  }

  function prepare(part, slot) {
    const mats = [];
    part.traverse(o => {
      if (o.userData.pocket) return;
      if (talking && slot === 'body' && o.isSkinnedMesh) speechMorph(o, cfg.body);
      if (slot === 'bottoms' && o.isSkinnedMesh && !o.geometry.userData.hipEase) {
        // Leave room for the hips at the waist seam on fitted models.
        const pos = o.geometry.attributes.position;
        for (let i = 0; i < pos.count; i++) {
          const y = pos.getY(i);
          const ease = 1 - THREE.MathUtils.smoothstep(Math.abs(y - 0.847), 0.04, 0.13);
          pos.setX(i, pos.getX(i) * (1 + 0.075 * ease));
          pos.setZ(i, pos.getZ(i) * (1 + 0.082 * ease));
        }
        pos.needsUpdate = true;
        o.geometry.computeVertexNormals();
        o.geometry.userData.hipEase = true;
      }
      if (o.isBone && !o.userData.initRot) o.userData.initRot = o.rotation.clone();
      if (o.isMesh || o.isSkinnedMesh) {
        o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
        const list = Array.isArray(o.material) ? o.material : [o.material];
        const converted = list.map(m => m ? physicalize(m, slot) : m);
        o.material = Array.isArray(o.material) ? converted : converted[0];
        mats.push(...converted.filter(Boolean));
      }
    });
    slotMats[slot] = [...new Set(mats)];
    return part;
  }

  function rebuildRig() {
    bones = {}; blinkMeshes = [];
    for (const part of Object.values(current)) {
      if (!part) continue;
      part.traverse(o => {
        if (o.isBone) {
          (bones[o.name] ||= []).push(o);
          if (o.userData.initRot) o.rotation.copy(o.userData.initRot);
        }
        if ((o.isMesh || o.isSkinnedMesh) &&
            o.morphTargetDictionary?.blink_left !== undefined)
          blinkMeshes.push(o);
      });
    }
    group.updateMatrixWorld(true);
    const zAxis = new THREE.Vector3(0, 0, 1);
    const armDrop = cfg.body === 'female' ? 0.55 : 0.78;
    (bones.upperarm_l || []).forEach(b => b.rotateOnWorldAxis(zAxis, -armDrop));
    (bones.upperarm_r || []).forEach(b => b.rotateOnWorldAxis(zAxis, armDrop));
    (bones.lowerarm_l || []).forEach(b => b.rotateOnWorldAxis(zAxis, 0.10));
    (bones.lowerarm_r || []).forEach(b => b.rotateOnWorldAxis(zAxis, -0.10));
    const rot = (n, x, y, z) => (bones[n] || []).forEach(b => {
      b.rotation.x += x; b.rotation.y += y; b.rotation.z += z; });
    rot('clavicle_l', 0, 0, 0.05); rot('clavicle_r', 0, 0, -0.05);
    for (const n of Object.keys(bones)) {
      const m = n.match(/^(index|middle|ring|pinky|thumb)_0([123])_[lr]$/);
      if (!m) continue;
      const curl = m[1] === 'thumb' ? 0.04 : 0.05 + Number(m[2]) * 0.025;
      (bones[n] || []).forEach(b => { b.rotation.x += curl; });
    }
    rot('head', -0.02, face ? 0.03 : 0.06, 0);
    baseRot = {};
    for (const n of ['spine_03', 'spine_02', 'pelvis', 'head', 'neck_01',
                     'clavicle_l', 'clavicle_r',
                     'upperarm_l', 'upperarm_r',
                     'lowerarm_l', 'lowerarm_r', 'eye_l', 'eye_r', 'jaw',
                     ...Object.keys(bones).filter(n =>
                       /^(index|middle|ring|pinky|thumb)_0[123]_[lr]$/.test(n)
                       // Волосся теж: без базової ротації вторинний рух
                       // волосся мовчки ніколи не застосовувався.
                       || /hair/i.test(n))])
      baseRot[n] = (bones[n] || []).map(b => b.rotation.clone());
    const entries = re => Object.keys(bones)
      .filter(n => re.test(n))
      .map(n => [n, bones[n], baseRot[n] || []]);
    fingerBones = entries(/^(index|middle|ring|pinky)_0[123]_[lr]$/);
    hairBones = entries(/hair/i);
  }

  function tint(mats, hex) {
    if (!hex || !mats) return;
    const want = new THREE.Color(hex);
    for (const mat of mats) {
      const baseColor = mat.userData.baseColor;
      if (mat.userData.orysaFixedAccent && baseColor) {
        mat.color.copy(baseColor);
        if (renderer.cpu) mat.userData.previewColor = baseColor.clone();
        continue;
      }
      if (renderer.cpu) mat.userData.previewColor = want;
      if (!baseColor) continue;
      const def = mat.userData.tint?.default
        ? new THREE.Color(mat.userData.tint.default) : null;
      if (def) {
        mat.color.setRGB(
          baseColor.r * want.r / Math.max(def.r, 0.02),
          baseColor.g * want.g / Math.max(def.g, 0.02),
          baseColor.b * want.b / Math.max(def.b, 0.02));
      } else {
        mat.color.setRGB(
          Math.min(4, want.r / Math.max(baseColor.r, 0.04)),
          Math.min(4, want.g / Math.max(baseColor.g, 0.04)),
          Math.min(4, want.b / Math.max(baseColor.b, 0.04)));
      }
    }
  }

  // Framing belongs to the viewer, never to the saved appearance.
  let zoom = 1, transition;
  function setZoom(level) {
    if (face || posterMode || ![1, 2, 3, 'shoes'].includes(level)) return;
    zoom = level;
    dust.visible = level === 1;
    const shoes = level === 'shoes';
    const eyes = level === 1 || shoes ? null : eyeLandmarks(current.body);
    const height = eyes?.center.y ?? 1.52;
    const y = shoes ? 0.24 : level === 1 ? 0.88 : height - (level === 2 ? 0.25 : 0.035);
    transition = { start: performance.now(), from: camBase.clone(),
      to: shoes ? new THREE.Vector3(0, 0.61, 1.55)
        : new THREE.Vector3(0, y + (level === 1 ? 0.10 : 0.06), 3.45 / level),
      fromY: camTarget.y, y };
    if (reduced) updateZoom(1);
  }
  function updateZoom(progress) {
    const k = progress * progress * (3 - 2 * progress);
    camBase.lerpVectors(transition.from, transition.to, k);
    camTarget.y = THREE.MathUtils.lerp(transition.fromY, transition.y, k);
    camera.position.copy(camBase);
    camera.lookAt(camTarget);
    if (progress === 1) transition = null;
  }
  function syncHeadwear() {
    if (renderer.cpu) renderer.dirty = true;
    if (zoom > 1) setZoom(zoom);
    const worn = accessoryGroup?.name === 'headwear';
    if (!face && !worn) return;
    const eyes = eyeLandmarks(current.body);
    if (!eyes) return;
    if (worn) fitHeadwear(eyes, accessoryGroup, cfg);
    if (face) {
      // Leave room above the eyes for headwear in the square poster crop.
      camTarget.y = eyes.center.y - 0.018;
      camera.position.y = camBase.y = camTarget.y + 0.06;
      camera.lookAt(camTarget);
    }
  }

  function buildAccessory() {
    if (accessoryGroup) {
      accessoryGroup.removeFromParent();
      // Кожна зміна образу перебудовує аксесуар: без dispose геометрії
      // й матеріали течуть у GPU-памʼять на довгій сесії гардероба.
      const geos = new Set(), mats = new Set();
      accessoryGroup.traverse(o => {
        if (o.geometry) geos.add(o.geometry);
        const list = Array.isArray(o.material) ? o.material
          : o.material ? [o.material] : [];
        list.forEach(m => mats.add(m));
      });
      geos.forEach(g => g.dispose());
      mats.forEach(m => m.dispose());
      accessoryGroup = null;
    }
    const kind = cfg.accessory;
    if (!kind || kind === 'none') return;
    const color = new THREE.Color(cfg.accessory_color || '#22252a');
    if (['glasses','sunglasses','cap','headphones'].includes(kind)) {
      accessoryGroup = makeHeadwear(kind, color);
      current.body.getObjectByName('head').add(accessoryGroup);
      return;
    }
    const mat = new THREE.MeshPhysicalMaterial({ color, roughness: 0.35,
      clearcoat: 0.6, sheen: 0.4 });
    const dark = new THREE.MeshPhysicalMaterial({ color: 0x11131a,
      roughness: 0.08, clearcoat: 1, transparent: true, opacity: 0.88 });
    accessoryGroup = new THREE.Group();
    const add = (geo, material, x, y, z, rx = 0, ry = 0, rz = 0, s = [1, 1, 1]) => {
      const mesh = new THREE.Mesh(geo, material);
      mesh.position.set(x, y, z); mesh.rotation.set(rx, ry, rz);
      mesh.scale.set(...s); mesh.castShadow = true;
      accessoryGroup.add(mesh); return mesh;
    };
    if (kind === 'backpack') {
      add(new THREE.BoxGeometry(0.34, 0.46, 0.17), mat, 0, 1.12, -0.24);
      add(new THREE.BoxGeometry(0.24, 0.2, 0.05), dark, 0, 1.02, -0.345);
    } else if (kind === 'watch') {
      const hand = new THREE.Vector3(-0.42, 0.82, 0.05);
      bones.hand_l?.[0]?.getWorldPosition(hand);
      add(new THREE.TorusGeometry(0.04, 0.012, 10, 28), mat,
          hand.x, hand.y + 0.07, hand.z, Math.PI / 2.4, 0, 0.4);
    }
    group.add(accessoryGroup);
  }

  // Body and clothing share the same rest-space fit transform.  The
  // head/neck, forearms, hands and lower legs remain at their original size.
  // Keep immutable rest positions so repeated slider changes never accumulate.
  const buildRest = new Map();
  function resetBuild() {
    for (const [geometry, rest] of buildRest) {
      for (const [attribute, values] of rest) {
        attribute.array.set(values);
        attribute.needsUpdate = true;
      }
      geometry.computeBoundingBox();
      geometry.computeBoundingSphere();
      // Three caches morph target data in GPU textures. Disposing the
      // geometry buffers makes it upload the restored targets next frame.
      geometry.dispose();
    }
    buildRest.clear();
  }
  function fitBuild() {
    const build = THREE.MathUtils.clamp(Number.isFinite(cfg.build) ? cfg.build : 1, .9, 1.1);
    // Ease the tee above verified high waistbands. Keep other top styles
    // untouched until their own clearance is measured.
    const easeTee = current.top?.userData.file === 'top-tshirt' &&
      ['bottoms-jeans', 'bottoms-shorts', 'bottoms-skirt', 'bottoms-orysa-axis', 'bottoms-orysa-aura'].includes(current.bottoms?.userData.file) &&
      cfg.bottoms !== 'cargo';
    if (build === 1 && !easeTee) return;
    const point = (x, y, z, hem = false) => {
      const vertical = THREE.MathUtils.smoothstep(y, .45, .83) *
        (1 - THREE.MathUtils.smoothstep(y, 1.34, 1.48));
      const torso = 1 - THREE.MathUtils.smoothstep(Math.abs(x), .23, .34);
      const weight = vertical * torso * (build - 1);
      // Keep the shirt outside the high waistband, with a smooth, local
      // flare that tapers back into the torso above the waist.
      const ease = hem ? THREE.MathUtils.smoothstep(y, .70, .82) *
        (1 - THREE.MathUtils.smoothstep(y, .94, 1.07)) : 0;
      const width = (1 + weight) * (1 + .105 * ease);
      const depth = (1 + weight) * (1 + .155 * ease);
      return weight || ease ? [x * width, y, .035 + (z - .035) * depth] : [x, y, z];
    };
    for (const slot of ['body', 'top', 'inner', 'bottoms']) {
      const hem = slot === 'top' && easeTee;
      if (build === 1 && !hem) continue;
      current[slot]?.traverse(mesh => {
        if (!mesh.isSkinnedMesh || (slot === 'body' && mesh.name !== 'Body')) return;
        const geometry = mesh.geometry, position = geometry.attributes.position;
        if (!position || buildRest.has(geometry)) return;
        const morphs = geometry.morphAttributes.position || [];
        const rest = new Map([position, geometry.attributes.normal, ...morphs]
          .filter(Boolean).map(attribute => [attribute, attribute.array.slice()]));
        buildRest.set(geometry, rest);
        for (let i = 0; i < position.count; i++) {
          const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
          const fitted = point(x, y, z, hem);
          position.setXYZ(i, ...fitted);
          // Transform the morph endpoints with the same taper, so the
          // male/female fitting targets still follow the resized base.
          for (const morph of morphs) {
            // Quantized targets store normalized int16 values. Read via
            // BufferAttribute accessors, never raw integer arrays.
            const dx = morph.getX(i), dy = morph.getY(i), dz = morph.getZ(i);
            if (geometry.morphTargetsRelative) {
              const target = point(x + dx, y + dy, z + dz, hem);
              morph.setXYZ(i, target[0] - fitted[0], target[1] - fitted[1], target[2] - fitted[2]);
            } else morph.setXYZ(i, ...point(dx, dy, dz, hem));
          }
        }
        position.needsUpdate = true;
        morphs.forEach(morph => { morph.needsUpdate = true; });
        geometry.computeVertexNormals();
        geometry.computeBoundingBox();
        geometry.computeBoundingSphere();
        geometry.dispose();
      });
    }
  }

  function applyLook() {
    tint((slotMats.body || []).filter(m => m.name === 'Skin'),
         cfg.skin_tone || cfg.skinTone);
    // Use the iris texture's own calibration. The cornea supplies the highlight.
    tint((slotMats.body || []).filter(m => /^iris$/i.test(m.name)), cfg.eye_color);
    const hairColor = cfg.hair_color || cfg.hairColor;
    tint(slotMats.hair, hairColor);
    if (hairColor) {
      for (const mat of slotMats.hair || []) {
        if (/hair/i.test(mat.name)) mat.sheenColor.set(hairColor);
      }
    }
    if (current.top !== fittedTop) {
      tint(slotMats.top, cfg.top_color);
      for (const mat of slotMats.top || []) {
        if (!mat.userData.orysaCollection) setGarmentPrint(mat, cfg.top || 'tshirt');
        mat.userData.initialFinish ??= [mat.roughness,mat.clearcoat];
        const finish = {sofia_biker:[.39,.23],sofia_lilac:[.52,.14],
          sofia_trench:[.96,0],sofia_bomber:[.66,.08]}[cfg.top] || mat.userData.initialFinish;
        const compile = !!mat.clearcoat !== !!finish[1];
        [mat.roughness,mat.clearcoat] = finish;
        if (compile) mat.needsUpdate = true;
      }
      if (current.top?.userData.file === 'top-jacket') current.top.traverse(part => {
        if (!part.isMesh || part.userData.cut === cfg.top) return;
        const g = part.geometry, p = g.attributes.position;
        const morphs = g.morphAttributes.position || [];
        const normals = g.attributes.normal;
        // All cut variants derive from the same original rest shape and
        // quantized fitting targets, not the previously selected variant.
        const base = g.userData.originalJacket ||= {
          position: p.array.slice(), normal: normals?.array.slice(),
          morphs: morphs.map(morph => morph.array.slice())
        };
        p.array.set(base.position);
        if (normals && base.normal) normals.array.set(base.normal);
        morphs.forEach((morph, i) => morph.array.set(base.morphs[i]));
        const trench = cfg.top === 'sofia_trench';
        const cropped = cfg.top === 'sofia_lilac' || cfg.top === 'sofia_bomber';
        // The shipped coat ends partly past the wrist joint. Shorten only
        // its distal sleeve along the bind-space forearm axis, instead of
        // scaling the arm or inflating the cuff. A smooth taper preserves
        // the original opening width and the elbow/torso geometry.
        const sleeves = {};
        if (part.isSkinnedMesh && g.attributes.skinIndex && g.attributes.skinWeight) {
          const inverseBind = part.bindMatrix.clone().invert();
          for (const side of ['l', 'r']) {
            const elbow = part.skeleton.bones.findIndex(bone => bone.name === 'lowerarm_' + side);
            const wrist = part.skeleton.bones.findIndex(bone => bone.name === 'hand_' + side);
            if (elbow < 0 || wrist < 0) continue;
            const joint = index => new THREE.Vector3()
              .setFromMatrixPosition(part.skeleton.boneInverses[index].clone().invert())
              .applyMatrix4(inverseBind);
            const at = joint(wrist);
            const axis = at.clone().sub(joint(elbow)).normalize();
            sleeves[side] = {elbow, wrist, at, axis};
          }
        }
        const index = g.attributes.skinIndex, weight = g.attributes.skinWeight;
        const getSleeve = i => {
          let best = null, influence = 0;
          if (!index || !weight) return [best, influence];
          for (const sleeve of Object.values(sleeves)) {
            let w = 0;
            for (let k = 0; k < 4; k++) {
              const bone = index.getComponent(i, k);
              if (bone === sleeve.elbow || bone === sleeve.wrist) w += weight.getComponent(i, k);
            }
            if (w > influence) { best = sleeve; influence = w; }
          }
          return [best, influence];
        };
        const cut = (x, y, z, sleeve, influence) => {
          if (sleeve && influence > 0) {
            const {at, axis} = sleeve;
            const along = (x - at.x) * axis.x + (y - at.y) * axis.y + (z - at.z) * axis.z;
            const shift = .025 * influence * THREE.MathUtils.smoothstep(along, -.075, .015);
            x -= shift * axis.x; y -= shift * axis.y; z -= shift * axis.z;
          }
          if (!trench && !cropped) return [x, y, z];
          const hem = (1 - THREE.MathUtils.smoothstep(y, .81, 1.11)) *
            (1 - THREE.MathUtils.smoothstep(Math.abs(x), .2, .31));
          const flare = 1 + hem * (trench ? .175 : .045);
          return [x * flare, y + hem * (trench ? -.13 : .086), z * flare];
        };
        for (let i = 0; i < p.count; i++) {
          const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
          const [sleeve, influence] = getSleeve(i);
          const fitted = cut(x, y, z, sleeve, influence);
          p.setXYZ(i, ...fitted);
          // Fit the gender morph endpoints through the same cuff/cut function.
          // Accessors decode normalized Int16 deltas before arithmetic.
          for (const morph of morphs) {
            const dx = morph.getX(i), dy = morph.getY(i), dz = morph.getZ(i);
            if (g.morphTargetsRelative) {
              const target = cut(x + dx, y + dy, z + dz, sleeve, influence);
              morph.setXYZ(i, target[0] - fitted[0], target[1] - fitted[1], target[2] - fitted[2]);
            } else morph.setXYZ(i, ...cut(dx, dy, dz, sleeve, influence));
          }
        }
        g.computeVertexNormals();
        p.needsUpdate = true;
        if (normals) normals.needsUpdate = true;
        morphs.forEach(morph => { morph.needsUpdate = true; });
        g.computeBoundingBox();
        g.computeBoundingSphere();
        // Force Three's cached morph data to follow the newly selected cut.
        g.dispose();
        part.userData.cut=cfg.top;
      });
    }
    for (const mat of slotMats.inner || []) {
      if (fittedTop) mat.color.copy(mat.userData.baseColor);
      setGarmentPrint(mat, 'inner');
    }
    tint(slotMats.bottoms, cfg.bottom_color);
    tint(slotMats.shoes, cfg.shoe_color);
    for (const mat of slotMats.bottoms || []) if (!mat.userData.orysaCollection) setGarmentPrint(mat, cfg.bottoms || 'jeans');
    for (const mat of slotMats.shoes || []) if (!mat.userData.orysaCollection) setGarmentPrint(mat, cfg.shoes || 'sneakers');
    const female = cfg.body === 'female';
    for (const [slot, part] of Object.entries(current)) {
      if (!part || slot === 'body') continue;
      part.traverse(o => {
        const dict = o.morphTargetDictionary;
        if (!dict || !o.morphTargetInfluences) return;
        if (dict.gender_female !== undefined)
          o.morphTargetInfluences[dict.gender_female] = female ? 0.92 : 0;
        if (dict.gender_male !== undefined)
          o.morphTargetInfluences[dict.gender_male] = female ? 0 : 0.88;
      });
    }
    fitBuild();
    fitPockets(current.bottoms, cfg.bottoms === 'cargo', cfg.bottom_color);
    const lights = SCENES[cfg.scene] || SCENES.studio;
    key.color.set(lights[0]); fill.color.set(lights[1]); rim.color.set(lights[2]);
    buildAccessory();
    syncHeadwear();
    if (renderer.cpu) renderer.dirty = true;
    canvas.dataset.avatarConfig = JSON.stringify(cfg);
  }

  const wantedFile = slot => {
    if (slot === 'inner')
      return ['top-jacket', 'top-orysa-meridian'].includes(FILES.top[cfg.top]) ? FILES.top.tshirt : null;
    if (slot === 'body') return FILES.body[cfg.body] || FILES.body.male;
    if (slot === 'hair')
      return cfg.hair_style === 'bald' ? null
        : FILES.hair[cfg.hair_style] || FILES.hair.short;
    return FILES[slot][cfg[slot]] || Object.values(FILES[slot])[0];
  };

  let swapToken = 0;
  async function setConfig(next = {}, useFit = false) {
    const prevCfg = cfg;
    cfg = { ...cfg, ...next };
    const token = ++swapToken;
    let rigChanged = false;
    try {
      // Спочатку завантажуємо ВСІ нові частини паралельно й лише потім
      // міняємо сцену одним махом: збій однієї моделі не лишає людину
      // напівпереодягненою, а старий образ лишається цілим.
      const changes = [];
      for (const slot of ['body', 'hair', 'top', 'inner', 'bottoms', 'shoes']) {
        const file = wantedFile(slot);
        // A fitted jacket and the original jacket can have the same file name.
        const switchFit = slot === 'top' && fittedTop && (current.top === fittedTop) !== useFit;
        if (!switchFit && file === (current[slot]?.userData.file ?? null)) continue;
        changes.push({ slot, file });
      }
      const parts = await Promise.all(changes.map(({ slot, file }) => {
        if (slot === 'top' && useFit) return fittedTop;
        return file ? load(file) : null;
      }));
      if (token !== swapToken) return cfg;
      rigChanged = changes.length > 0;
      resetBuild();
      // The cached tee can move between outer and inner layers in one swap.
      // Detach both first, then assign materials only for the winning request.
      for (const { slot } of changes) {
        if (!current[slot]) continue;
        // Keep both alternatives in the scene for disposal when the preview closes.
        if (fittedTop) current[slot].visible = false;
        else group.remove(current[slot]);
      }
      changes.forEach(({ slot, file }, i) => {
        const part = parts[i] ? prepare(parts[i], slot) : null;
        current[slot] = part;
        if (!part) { slotMats[slot] = []; return; }
        part.visible = true;
        part.userData.file = file;
        if (!part.parent) group.add(part);
      });
    } catch (err) {
      if (token === swapToken) cfg = prevCfg;
      throw err;
    }
    // Colour/pose changes must not reset the active skeleton to rest.
    if (rigChanged) rebuildRig();
    applyLook();
    return cfg;
  }

  const editor = canvas.hasAttribute('data-avatar-editor');
  group.rotation.y = editor ? 0 : face ? -0.05 : -0.12;
  try {
    await setConfig(cfg);
    if (jacketSource) {
      const source = localJacket || await load('triposr-jacket');
      try {
        resetBuild();
        fitStudioJacket(current.top, source);
        fitBuild();
        fittedTop = current.top;
        cache.delete(fittedTop.userData.file);
        canvas.dataset.jacketFit = 'skinned';
      } finally {
        source.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); });
      }
    }
  } catch (error) {
    scene.environment?.dispose();
    renderer.dispose();
    renderer.forceContextLoss?.();
    throw error;
  }
  let introStart = performance.now();
  const introFrom = group.rotation.y - (reduced || editor ? 0 : 0.55);
  let dragging = false;
  // Один AbortController на всі слухачі mount: stop() знімає все,
  // інакше кожен постер лишав мертві window-обробники.
  const lifecycle = new AbortController();
  const sig = { signal: lifecycle.signal };

  let targetY = group.rotation.y;
  // Відео образу: плавний оберт 360° за заданий час (easing in-out).
  let spinStart = 0, spinMs = 0, spinFrom = 0;
  function spin(durationMs = 4000) {
    if (reduced) return false;
    spinStart = performance.now(); spinMs = durationMs;
    spinFrom = group.rotation.y;
    return true;
  }
  // Погляд за курсором/дотиком: людина дивиться на глядача, а не повз.
  let gazeX = 0, gazeY = 0, gazeTX = 0, gazeTY = 0, gazePointerAt = -1e9;
  const jawMotion = spring(48), nodMotion = spring(13);
  let speakingTarget = 0, sampleAt = -Infinity;
  const onSpeaking = e => {
    sampleAt = performance.now();
    speakingTarget = Math.max(0, Math.min(1, Number(e.detail) || 0));
  };
  if (talking) addEventListener('orysa:speaking', onSpeaking, sig);
  canvas.addEventListener('pointermove', e => {
    const r = canvas.getBoundingClientRect();
    gazeTX = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width - 0.5) * 2));
    gazeTY = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height - 0.5) * 2));
    gazePointerAt = performance.now();
  }, sig);
  canvas.addEventListener('pointerleave', () => { gazePointerAt = -1e9; }, sig);
  bindTurn(canvas, lifecycle.signal, () => {
    dragging = true;
    canvas.dispatchEvent(new Event('avatarfreeturn'));
    spinMs = 0; targetY = group.rotation.y;
    introStart = performance.now() - 1000;
  }, delta => { targetY += delta; }, () => { dragging = false; });
  let keyTurnAt = -1e9;
  canvas.addEventListener('keydown', e => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    if (spinMs || performance.now() - introStart < 900) targetY = group.rotation.y;
    canvas.dispatchEvent(new Event('avatarfreeturn'));
    targetY += e.key === 'ArrowLeft' ? -0.35 : 0.35;
    spinMs = 0;
    introStart = performance.now() - 1000;
    keyTurnAt = performance.now();
  }, sig);

  let currentDpr = Math.min(devicePixelRatio || 1, 2);
  function resize() {
    const w = canvas.clientWidth || 360, h = canvas.clientHeight || 420;
    renderer.setPixelRatio(currentDpr);
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  resize();
  // Resize під час повороту телефона стріляє десятками подій:
  // один перерахунок на кадр замість setSize на кожну подію.
  let resizeQueued = false;
  function queueResize() {
    if (resizeQueued) return;
    resizeQueued = true;
    requestAnimationFrame(() => { resizeQueued = false; if (!stopped) resize(); });
  }
  addEventListener('resize', queueResize, sig);
  // Контейнер може змінитися без resize вікна (вкладка My World,
  // шрифт, розгорнутий details): без RO канвас лишається розтягнутим.
  const ro = typeof ResizeObserver === 'function'
    ? new ResizeObserver(queueResize) : null;
  if (ro) ro.observe(canvas);

  // Втрата WebGL-контексту (скидання GPU, брак пам'яті на телефоні):
  // без preventDefault браузер не відновить контекст і аватар назавжди
  // стане порожнім прямокутником. Пауза рендеру + переініціалізація
  // матеріалів після відновлення.
  let contextLost = false;
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    contextLost = true;
    canvas.dataset.avatarContext = 'lost';
  }, sig);
  canvas.addEventListener('webglcontextrestored', () => {
    contextLost = false;
    canvas.dataset.avatarContext = 'restored';
    scene.traverse((obj) => {
      const mats = Array.isArray(obj.material) ? obj.material
        : obj.material ? [obj.material] : [];
      mats.forEach((m) => { m.needsUpdate = true; });
    });
    resize();
  }, sig);

  let visible = true;
  // Економія батареї/трафіку: Save-Data — рендер через кадр (~30 FPS),
  // рух лишається плавним, GPU відпочиває вдвічі більше.
  const saveData = !!(navigator.connection && navigator.connection.saveData);
  // Низький заряд без зарядки — той самий режим ~30 FPS, що й Save-Data.
  let lowBattery = false;
  if (navigator.getBattery) {
    navigator.getBattery().then((b) => {
      const upd = () => {
        lowBattery = !b.charging && b.level <= 0.2;
        canvas.dataset.lowBattery = lowBattery ? "1" : "0";
      };
      upd();
      b.addEventListener("levelchange", upd);
      b.addEventListener("chargingchange", upd);
    }).catch(() => {});
  }
  let frameSkip = false;
  const io = new IntersectionObserver(([e]) => visible = e.isIntersecting);
  io.observe(canvas);
  let nextBlink = 1.6, blinkT = -1, frames = 0, fpsT = 0;
  let goodWindows = 0, shadowTick = 0;
  let doubleBlink = false;
  // Власний накопичений час анімації: після фону/прихованої вкладки
  // дихання й кліпання продовжуються з того ж місця, а не стрибають
  // на хвилини вперед (THREE.Clock elapsedTime так і робив).
  let animT = 0, lastFrameAt = performance.now(), lastRenderAt = 0;
  let stopped = false;
  const poseBlend = {wave:0,hero:0,bow:0,jump:0,dance:0};
  function frame(now) {
    if (stopped) return;
    requestAnimationFrame(frame);
    now = now || performance.now();
    if (!visible || document.hidden || contextLost) {
      lastFrameAt = now;
      frames = fpsT = goodWindows = 0;
      return;
    }
    if (renderer.cpu) {
      // Reuse the last frame until pose, camera, slot, framing or rotation changes.
      const tag = [targetY, camera.zoom, ...camera.position.toArray(), swapToken].join('/');
      if (!renderer.dirty && renderer.tag === tag) return;
      renderer.tag = tag;
    }
    const turning = dragging || Math.abs(targetY - group.rotation.y) > 0.0001;
    if (saveData || lowBattery) {
      frameSkip = !frameSkip;
      if (frameSkip && !renderer.cpu) return;
    }
    // Спокійна сцена (без drag/spin/інтро) не потребує 60 FPS:
    // дихання й кліпання плавні й на 30, GPU/батарея відпочивають.
    const introDone = reduced
      || performance.now() - introStart > 950;
    if (!renderer.cpu && !turning && !transition && !spinMs && introDone
        && now - lastRenderAt < 33) return;
    // Reduced-motion: сцена статична, рендер 5 кадрів/с вистачає для
    // повороту клавішами й економить батарею; drag/spin — без тротлінгу.
    if (!renderer.cpu && reduced && !turning && !spinMs
        && now - keyTurnAt > 350 && now - lastRenderAt < 200) {
      return;
    }
    if (transition) updateZoom(THREE.MathUtils.clamp((now - transition.start) / 360, 0, 1));
    lastRenderAt = now;
    // Keep simulation steps bounded, but measure throughput in real time.
    const elapsed = Math.max(0, (now - lastFrameAt) / 1000);
    const dt = Math.min(elapsed, 0.05);
    lastFrameAt = now;
    animT += dt;
    const t = animT;
    const introK = reduced ? 1
      : Math.min(1, (performance.now() - introStart) / 900);
    const introEase = 1 - Math.pow(1 - introK, 3);
    if (spinMs && !dragging) {
      const k = Math.min(1, (performance.now() - spinStart) / spinMs);
      const ease = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      group.rotation.y = spinFrom + Math.PI * 2 * ease;
      if (k >= 1) { spinMs = 0; targetY = group.rotation.y; }
    } else if (introK < 1 && !dragging)
      group.rotation.y = introFrom + (targetY - introFrom) * introEase;
    else
      group.rotation.y = reduced || !turning ? targetY
        : THREE.MathUtils.damp(group.rotation.y, targetY, dragging ? 35 : 19, dt);
    if (!reduced) {
      // Дихання не чиста синусоїда: вдих коротший, видих довший,
      // між ними пауза — як у живої людини, а не метронома.
      const breathPhase = (t * 1.35 / (Math.PI * 2)) % 1;
      const breathWave = breathPhase < 0.38
        ? Math.sin(breathPhase / 0.38 * Math.PI / 2)
        : breathPhase < 0.82
          ? Math.cos((breathPhase - 0.38) / 0.44 * Math.PI / 2)
          : 0;
      const breath = (breathWave - 0.45) * 0.011;
      // Світанковий контур дихає разом із людиною: ледь помітний
      // пульс світла (±6%), не стробоскоп; reduced-motion — статично.
      rim.intensity = 1.9 * (1 + breathWave * 0.06 - 0.03);
      (bones.spine_03 || []).forEach((b, i) => {
        if (baseRot.spine_03[i]) b.rotation.x = baseRot.spine_03[i].x + breath;
      });
      // Нижчий відділ хребта дихає у протифазі — грудна клітка рухається
      // хвилею, а не одним шарніром.
      (bones.spine_02 || []).forEach((b, i) => {
        if (baseRot.spine_02?.[i])
          b.rotation.x = baseRot.spine_02[i].x - breath * 0.55;
      });
      // Мікро-кивок: раз на ~7 секунд людина ледь киває, ніби слухає.
      // Детермінований цикл без випадковості й різких рухів.
      const nodPhase = (t % 7.3) / 1.2;
      const microNod = nodPhase < 1
        ? Math.sin(nodPhase * Math.PI) * 0.022 : 0;
      (bones.pelvis || []).forEach((b, i) => {
        if (baseRot.pelvis[i])
          b.rotation.z = baseRot.pelvis[i].z + Math.sin(t * 0.32) * 0.012;
      });
      // Без курсора погляд рухається саккадами, як у живої людини:
      // фіксація ~2.8 с на точці, потім швидкий стрибок до нової.
      // Ціль детермінована (хеш номера фіксації), без випадковості.
      let gazeSpeed = 4;
      if (performance.now() - gazePointerAt > 2500) {
        const fixation = Math.floor(t / 2.8);
        const hash = Math.sin(fixation * 127.1) * 43758.5453;
        const hash2 = Math.sin(fixation * 311.7) * 12543.123;
        gazeTX = ((hash - Math.floor(hash)) - 0.5) * 1.1;
        gazeTY = ((hash2 - Math.floor(hash2)) - 0.5) * 0.55;
        gazeSpeed = 9;  // саккада швидка, голова наздоганяє м'якше
      }
      gazeX += (gazeTX - gazeX) * Math.min(1, dt * gazeSpeed);
      gazeY += (gazeTY - gazeY) * Math.min(1, dt * gazeSpeed);
      // Lip-sync (talking-avatar ідея, власна реалізація): рівень
      // голосу з дзвінка рухає щелепу/голову, без запису аудіо.
      const target = now - sampleAt < 140 ? speakingTarget : 0;
      const speaking = talking ? jawMotion(target, dt) : 0;
      const nod = talking ? nodMotion(target, dt) : 0;
      if (talking) for (const mesh of blinkMeshes) {
        const index = mesh.morphTargetDictionary.jawOpen;
        if (index !== undefined) mesh.morphTargetInfluences[index] = speaking;
      }
      (bones.jaw || []).forEach((b, i) => {
        if (baseRot.jaw?.[i]) b.rotation.x = baseRot.jaw[i].x + speaking * 0.22;
      });
      (bones.head || []).forEach((b, i) => {
        if (!baseRot.head[i]) return;
        b.rotation.y = baseRot.head[i].y + Math.sin(t * 0.45) * 0.04 + gazeX * 0.14;
        b.rotation.x = baseRot.head[i].x + Math.sin(t * 0.8) * 0.01
          + gazeY * 0.07 + microNod + nod * 0.035;
        // Нахил цікавості: голова ледь хилиться у бік погляду.
        b.rotation.z = (baseRot.head[i].z || 0) + Math.sin(t * 0.27) * 0.012
          + gazeX * 0.025;
      });
      (bones.neck_01 || []).forEach((b, i) => {
        if (!baseRot.neck_01?.[i]) return;
        b.rotation.y = baseRot.neck_01[i].y + gazeX * 0.06
          + Math.sin(t * 0.45) * 0.015;
        b.rotation.x = baseRot.neck_01[i].x + gazeY * 0.03;
      });
      for (const n of ['clavicle_l', 'clavicle_r'])
        (bones[n] || []).forEach((b, i) => {
          if (!baseRot[n]?.[i]) return;
          b.rotation.z = baseRot[n][i].z
            + breath * 1.3 * (n.endsWith('_l') ? 1 : -1);
        });
      // Пальці ледь «дихають» — руки живі, не манекенні.
      for (const [n, list, base] of fingerBones)
        list.forEach((b, i) => {
          if (!base[i]) return;
          b.rotation.x = base[i].x
            + Math.sin(t * 0.9 + n.length + i) * 0.015;
        });
      // Вторинний рух волосся: легке погойдування за диханням і вагою.
      for (const [, list, base] of hairBones)
        list.forEach((b, i) => {
          if (!base[i]) return;
          b.rotation.x = base[i].x + breath * 2.6 + Math.sin(t * 0.9 + i) * 0.006;
          b.rotation.z = (base[i].z || 0) + Math.sin(t * 0.32) * 0.03;
        });
      for (const n of ['upperarm_l', 'upperarm_r'])
        (bones[n] || []).forEach((b, i) => {
          if (baseRot[n][i]) b.rotation.copy(baseRot[n][i]);
        });
      // Руки ледь погойдуються за диханням і переносом ваги — вторинний
      // рух замість застиглих «манекенних» рук. Пози додаються поверх.
      const armSway = breath * 2.2
        + Math.sin(t * 0.32) * 0.01;
      (bones.upperarm_l || []).forEach(b => { b.rotation.z -= armSway; });
      (bones.upperarm_r || []).forEach(b => { b.rotation.z += armSway; });
      for (const n of ['lowerarm_l', 'lowerarm_r'])
        (bones[n] || []).forEach((b, i) => {
          if (!baseRot[n]?.[i]) return;
          b.rotation.copy(baseRot[n][i]);
          b.rotation.x += breath * 1.8;
        });
      // Паралакс камери за поглядом: кілька сантиметрів, глибина сцени.
      camera.position.x = camBase.x + gazeX * 0.035;
      camera.position.y = camBase.y - gazeY * 0.022;
      camera.lookAt(camTarget);
      const pose = cfg.pose || 'idle';
      // Cross-fade offsets on the same rig, including every garment skeleton.
      // Use bounded simulation dt rather than frame count or wall-clock gaps.
      for (const name of Object.keys(poseBlend)) {
        const target = pose === name ? 1 : 0;
        const w = THREE.MathUtils.damp(poseBlend[name], target, 6, dt);
        poseBlend[name] = Math.abs(w - target) < .001 ? target : w;
      }
      const {wave, hero, bow, jump, dance} = poseBlend;
      // This rig's right arm moves outward with negative local Z.
      // Lift at the shoulder and wave with a smaller forearm movement,
      // rather than swinging the whole straight arm across the chest.
      (bones.upperarm_r || []).forEach(b =>
        b.rotation.z -= 1.05 * wave + .32 * hero);
      (bones.lowerarm_r || []).forEach(b =>
        b.rotation.z -= (1.75 + Math.sin(t * 5) * .13) * wave);
      (bones.upperarm_l || []).forEach(b => b.rotation.z += .32 * hero);
      (bones.spine_03 || []).forEach(b => { b.rotation.x += .55 * bow; });
      // Перенос ваги й саккади: тіло не стоїть як статуя, погляд
      // мікрозсувається, як у живої людини.
      group.position.x = Math.sin(t * 0.32) * 0.008;
      const saccade = Math.sin(t * 0.9) * 0.03 + Math.sin(t * 2.7) * 0.012;
      for (const n of ['eye_l', 'eye_r'])
        (bones[n] || []).forEach((b, i) => {
          if (!baseRot[n]?.[i]) return;
          b.rotation.y = baseRot[n][i].y + saccade + gazeX * 0.18;
          b.rotation.x = baseRot[n][i].x + gazeY * 0.1;
        });
      group.position.y = jump * Math.abs(Math.sin(t * 4.2)) * .16
        + dance * Math.abs(Math.sin(t * 5)) * .045;
      contact.position.x = group.position.x;
      // Дрейф пилу: повільний підйом і погойдування, без різких рухів.
      if (dust.visible) {
        const dp = dustGeo.attributes.position;
        for (let i = 0; i < dustCount; i++) {
          dp.array[i * 3 + 1] += dt * 0.012;
          if (dp.array[i * 3 + 1] > 2.05) dp.array[i * 3 + 1] = 0.02;
          dp.array[i * 3] += Math.sin(t * 0.4 + dustSeed[i]) * dt * 0.006;
        }
        dp.needsUpdate = true;
        dust.material.opacity = 0.38 + Math.sin(t * 0.7) * 0.12;
      }
      const air = Math.min(1, group.position.y * 3);
      contact.scale.setScalar(1 - air * 0.25);
      contact.material.opacity = 1 - air * 0.45;
      group.rotation.z = dance * Math.sin(t * 5) * .045;
      // Ковтання й мікро-опад плечей раз на ~26 с (people-motion P0):
      // короткий м'який імпульс 1.1 с, амплітуда ≤0.01 рад, лише
      // spine_03/neck_01 — фази дихання й кліпання не чіпаємо.
      // Детермінований цикл, як мікро-кивок; reduced-motion сюди не
      // доходить (увесь блок під if (!reduced)).
      const swallowPhase = (t % 26) / 1.1;
      if (swallowPhase < 1) {
        const swallow = Math.sin(swallowPhase * Math.PI) * 0.008;
        (bones.spine_03 || []).forEach((b, i) => {
          if (baseRot.spine_03[i]) b.rotation.x += swallow;
        });
        (bones.neck_01 || []).forEach((b, i) => {
          if (baseRot.neck_01?.[i]) b.rotation.x += swallow * 0.7;
        });
      }
      if (blinkT < 0 && t > nextBlink) blinkT = 0;
      if (blinkT >= 0) {
        blinkT += dt / 0.18;
        // Кліпання асиметричне: праве око запізнюється на ~12 мс і
        // закривається трохи глибше — обличчя не виглядає синхронним.
        const blinkCurve = x => x <= 0 || x >= 1 ? 0
          : Math.sin(x * Math.PI);
        const vL = blinkCurve(blinkT);
        const vR = Math.min(1, blinkCurve(blinkT - 0.075) * 1.04);
        for (const m of blinkMeshes) {
          m.morphTargetInfluences[m.morphTargetDictionary.blink_left] = vL;
          if (m.morphTargetDictionary.blink_right !== undefined)
            m.morphTargetInfluences[m.morphTargetDictionary.blink_right] = vR;
        }
        if (blinkT >= 1.08) {
          blinkT = -1;
          if (doubleBlink) { doubleBlink = false; nextBlink = t + 0.28; }
          else {
            doubleBlink = Math.random() < 0.18;
            nextBlink = t + 1.8 + Math.random() * 3.4;
          }
        }
      }
    }
    // Під час оберту/стрибка/танцю тінь щокадру, у спокої — через кадр.
    shadowTick++;
    renderer.shadowMap.needsUpdate = turning || !!spinMs
      || cfg.pose === 'jump' || cfg.pose === 'dance'
      || shadowTick % 4 === 0;
    renderer.render(scene, camera);
    if (elapsed > 1 || renderer.cpu) {
      frames = fpsT = goodWindows = 0;
      return;
    }
    frames++; fpsT += elapsed;
    if (fpsT >= 2) {
      const fps = Math.round(frames / fpsT);
      canvas.dataset.fps = String(fps);
      frames = 0; fpsT = 0;
      // Адаптивна роздільність із гістерезисом: вниз одразу (смикання
      // гірше за м'якість), вгору — лише після трьох добрих вікон
      // поспіль, інакше DPR стрибає туди-сюди кожні 2 с із resize.
      // Reduced-motion (5 FPS) і Save-Data (30 FPS) — свідомі тротлінги,
      // не слабкий GPU: роздільність за ними не знижуємо.
      const dpr = renderer.getPixelRatio();
      if (reduced || saveData) goodWindows = 0;
      else if (lowBattery) goodWindows = 0;
      else if (fps < 24 && dpr > 1) {
        goodWindows = 0;
        currentDpr = Math.max(1, dpr - 0.5); resize();
      } else if (fps >= (turning || spinMs || transition ? 51 : 28) && dpr < Math.min(devicePixelRatio || 1, 2)) {
        if (++goodWindows >= 3) {
          goodWindows = 0;
          currentDpr = Math.min(devicePixelRatio || 1, 2, dpr + 0.5);
          resize();
        }
      } else goodWindows = 0;
    }
  }
  frame();
  group.updateMatrixWorld(true);
  const wp = n => { const v = new THREE.Vector3();
    bones[n]?.[0]?.getWorldPosition(v);
    return [v.x, v.y, v.z].map(x => x.toFixed(2)).join(','); };
  canvas.dataset.bones = `pelvis=${wp('pelvis')} head=${wp('head')} hand_l=${wp('hand_l')}`;
  const bbox = new THREE.Box3().setFromObject(group);
  canvas.dataset.bbox = [bbox.min, bbox.max].map(v =>
    [v.x, v.y, v.z].map(n => n.toFixed(2)).join(',')).join(' / ');
  canvas.dataset.avatar3dReady = '1';
  // Move to the nearest equivalent angle after any number of free turns.
  // This only changes the viewport, never the saved appearance or zoom.
  function setViewAngle(degrees) {
    if (!Number.isFinite(degrees) || stopped || posterMode) return;
    spinMs = 0;
    keyTurnAt = performance.now();
    introStart = keyTurnAt - 1000;
    const turn = 2 * Math.PI;
    const angle = THREE.MathUtils.degToRad(degrees % 360);
    targetY = angle + Math.round((group.rotation.y - angle) / turn) * turn;
    if (reduced) group.rotation.y = targetY;
    renderer.shadowMap.needsUpdate = true;
  }
  function resetView() {
    spinMs = 0;
    introStart = performance.now() - 1000;
    targetY = Math.round(group.rotation.y / (2 * Math.PI)) * 2 * Math.PI;
    keyTurnAt = performance.now();
    setZoom(1);
  }
  async function compareJacket(originalTop, useFit) {
    if (!fittedTop || stopped) return;
    await setConfig({top:useFit ? 'jacket' : originalTop}, useFit);
    canvas.dataset.jacketFit = current.top === fittedTop ? 'skinned' : 'original';
  }
  return { scene, camera, renderer, group, setConfig, spin, syncHeadwear, setZoom, setViewAngle, resetView,
           compareJacket,
           stop: () => { if (stopped) return; stopped = true; ++swapToken;
                         lifecycle.abort(); io.disconnect(); if (ro) ro.disconnect();
                         scene.traverse((obj) => {
                           obj.geometry?.dispose?.();
                           const mats = Array.isArray(obj.material)
                             ? obj.material
                             : obj.material ? [obj.material] : [];
                           mats.forEach((m) => {
                             for (const v of Object.values(m))
                               if (v && v.isTexture) v.dispose();
                             m.dispose?.();
                           });
                         });
                         scene.environment?.dispose?.();
                         cache.clear();
                         renderer.dispose();
                         renderer.forceContextLoss?.(); },
           getConfig: () => ({ ...cfg }) };
}

// Процедурна мікротекстура речей вітрини: одна спільна 128px roughness-
// мапа на всі вітрини (не на кожну річ), памʼять під контролем.
let itemDetailRoughness = null;
function makeItemDetailRoughness() {
  if (itemDetailRoughness) return itemDetailRoughness;
  const S = 128, c = document.createElement('canvas');
  c.width = c.height = S;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(S, S);
  let seed = 424242;
  const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff)
    / 0x7fffffff;
  const grid = Array.from({ length: 32 * 32 }, rnd);
  const sample = (x, y) => {
    const gx = (x / S * 32) % 32, gy = (y / S * 32) % 32;
    const x0 = Math.floor(gx), y0 = Math.floor(gy);
    const fx = gx - x0, fy = gy - y0;
    const at = (xx, yy) => grid[((yy + 32) % 32) * 32 + ((xx + 32) % 32)];
    return at(x0, y0) * (1 - fx) * (1 - fy) + at(x0 + 1, y0) * fx * (1 - fy)
      + at(x0, y0 + 1) * (1 - fx) * fy + at(x0 + 1, y0 + 1) * fx * fy;
  };
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const v = Math.round(150 + sample(x, y) * 90);
    const i = (y * S + x) * 4;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
    img.data[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  itemDetailRoughness = new THREE.CanvasTexture(c);
  itemDetailRoughness.wrapS = itemDetailRoughness.wrapT =
    THREE.RepeatWrapping;
  itemDetailRoughness.repeat.set(10, 10);
  return itemDetailRoughness;
}

function shadeFabric(material) {
  // The two cloth layers can share vertices with opposite normals. Orient
  // them before interpolation, fading grazing contributions through zero
  // so rotating the garment doesn't abruptly flip a triangle's lighting.
  if (material.side === THREE.DoubleSide) {
    material.onBeforeCompile = shader => {
      shader.vertexShader = shader.vertexShader.replace(
        '#include <project_vertex>', `#include <project_vertex>
        vec3 toEye = isOrthographic ? vec3(0., 0., 1.) : normalize(-mvPosition.xyz);
        vNormal = vNormal * dot(vNormal, toEye) + 0.015 * toEye;`);
      // The vertex shader already accounts for both sides.
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <normal_fragment_begin>',
        THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''));
    };
  }
}

// One control group follows a loaded item between its card and the viewer.
const itemControls = new WeakMap();
export function placeItemControls(canvas) {
  const controls = itemControls.get(canvas);
  if (!controls) return;
  const frame = canvas.parentElement;
  if (frame?.matches('.item-viewer-frame, #preview')) frame.append(controls);
  else controls.remove();
}

function createItemControls(turn) {
  const uk = document.documentElement.lang.startsWith('uk');
  const controls = document.createElement('div');
  controls.className = 'item-turn';
  controls.setAttribute('role', 'group');
  controls.setAttribute('aria-label', uk ? 'Ракурс' : 'View angle');
  const labels = uk ? ['Повернути ліворуч', 'Початковий ракурс', 'Повернути праворуч']
                    : ['Turn left', 'Initial view', 'Turn right'];
  const keys = ['ArrowLeft', 'Home', 'ArrowRight'];
  const icons = ['M15 6l-6 6 6 6', 'M4 5v6h6 M4 11a8 8 0 1 1 2 6', 'M9 6l6 6-6 6'];
  labels.forEach((label, i) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.title = label;
    button.setAttribute('aria-label', label);
    button.setAttribute('aria-keyshortcuts', keys[i]);
    button.innerHTML = '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="' + icons[i] + '"/></svg>';
    button.onclick = () => turn(i - 1);
    controls.append(button);
  });
  controls.onkeydown = e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const index = keys.indexOf(e.key);
    if (index < 0) return;
    e.preventDefault();
    turn(index - 1);
  };
  return controls;
}

// Вітрина 3D-речі (Hyper3D): обертання, плавання, світанкове світіння.
// Моделі без текстур — колір дає матеріал і світло сцени, чесно й гарно.
export async function mountItem3D(canvas, opts = {}) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    || navigator.connection?.saveData;
  // A failed model download must not allocate a WebGL context on each retry.
  let model;
  if (opts.studioBytes instanceof ArrayBuffer) {
    model = studioMesh(opts.studioBytes);
  } else {
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    model = (await loader.loadAsync(opts.src)).scene;
  }
  const renderer = makeRenderer(canvas);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.15;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 50);
  const key = new THREE.DirectionalLight(opts.useModelColors ? 0xffffff : 0xffe3cf, 2.6);
  key.position.set(2.5, 3.5, 3); scene.add(key);
  const rim = new THREE.DirectionalLight(opts.rim || 0x8b6ff0, 2.2);
  rim.position.set(-3, 1.5, -2.5); scene.add(rim);
  scene.add(new THREE.HemisphereLight(opts.useModelColors ? 0xffffff : 0xffd9c4, 0x241d3a, 0.9));
  const tint = new THREE.Color(opts.color || 0xd9d2e8);
  const accent = new THREE.Color(opts.accent || opts.color || 0xd9d2e8);
  // Фініш речі з каталогу: тканина/хутро матові, глянець — clearcoat.
  const FINISH = { fabric: { rough: 0.92, coat: 0.08, metal: 0.0 },
                   fur: { rough: 1.0, coat: 0.04, metal: 0.0 },
                   matte: { rough: 0.68, coat: 0.18, metal: 0.02 },
                   gloss: { rough: 0.26, coat: 0.85, metal: 0.25 } };
  const finish = FINISH[opts.finish] || FINISH.matte;
  const detailRough = makeItemDetailRoughness();
  // Wardrobe assets already contain UV textures and a calibrated dye.  Use
  // those same details instead of painting every catalogue item a flat color.
  // Only opt-in wardrobe previews use this path; model-studio and other
  // marketplace assets keep their existing rendering behaviour.
  const wardrobe = ['tshirt', 'hoodie', 'shirt', 'jeans', 'shorts', 'skirt', 'sneakers', 'boots', 'orysa_meridian', 'orysa_axis', 'orysa_strata', 'orysa_flux', 'orysa_luma', 'orysa_aura'].includes(opts.garment);
  const wardrobeTextures = new Set(), originalMaterials = new Set();
  let meshIndex = 0;
  model.traverse((obj) => {
    if (obj.isMesh) {
      // Двотонове фарбування (dir-3d): детермінований хеш імені меша —
      // частина деталей іде в акцент, решта коливається ±5% світлоти:
      // сіра форма читається зібраною річчю, а не одним пластиком.
      let h = 2166136261;
      const key = (obj.name || '') + '#' + meshIndex++;
      for (let i = 0; i < key.length; i++) {
        h ^= key.charCodeAt(i); h = Math.imul(h, 16777619);
      }
      const frac = ((h >>> 0) % 1000) / 1000;
      const color = tint.clone();
      if (frac > 0.7) color.lerp(accent, 0.5);
      color.offsetHSL(0, 0, (frac - 0.5) * 0.1);
      const vertexColors = !!opts.useModelColors && obj.geometry.hasAttribute('color');
      if (vertexColors) color.set(0xffffff);
      const original = obj.material;
      if (wardrobe && original?.userData.orysaFixedAccent) {
        color.copy(original.color);
      } else if (wardrobe && original?.userData.tint?.default) {
        const base = original.color;
        const dye = new THREE.Color(original.userData.tint.default);
        color.setRGB(
          base.r * tint.r / Math.max(dye.r, .02),
          base.g * tint.g / Math.max(dye.g, .02),
          base.b * tint.b / Math.max(dye.b, .02));
      }
      if (wardrobe) {
        originalMaterials.add(original);
        for (const value of Object.values(original)) {
          if (value?.isTexture) wardrobeTextures.add(value);
        }
      }
      obj.material = new THREE.MeshPhysicalMaterial({
        ...(wardrobe ? {
          map: original.map || null,
          normalMap: original.normalMap || null,
          normalScale: original.normalScale?.clone() || new THREE.Vector2(1, 1),
          aoMap: original.aoMap || null,
        } : {}),
        vertexColors,
        side: opts.finish === 'fabric' ? obj.material.side : THREE.FrontSide,
        color, roughness: wardrobe && original.userData.orysaCollection ? original.roughness : finish.rough,
        metalness: wardrobe && original.userData.orysaCollection ? original.metalness : finish.metal,
        roughnessMap: wardrobe && original.roughnessMap || detailRough,
        clearcoat: finish.coat, clearcoatRoughness: 0.5,
        // Sheen тонується власним кольором деталі (people-clothing P0),
        // не фіксованим персиком для всіх речей.
        sheen: 0.4, sheenColor: color.clone()
          .lerp(new THREE.Color(0xffffff), 0.55),
        emissive: new THREE.Color(opts.rim || 0x8b6ff0),
        emissiveIntensity: 0.04 });
      if (opts.finish === 'fabric') shadeFabric(obj.material);
      if (wardrobe && !original.userData.orysaCollection) setGarmentPrint(obj.material, opts.garment);
    }
  });
  originalMaterials.forEach(material => material.dispose());
  const box = new THREE.Box3().setFromObject(model);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const holder = new THREE.Group();
  model.position.sub(center);
  holder.add(model); scene.add(holder);
  const fit = Math.max(size.x, size.y, size.z) || 1;
  camera.position.set(0, fit * 0.28, fit * 2.15);
  camera.lookAt(0, 0, 0);
  // Контактна тінь-світіння під річчю: пульс «кільця образу».
  const glow = new THREE.Mesh(
    new THREE.CircleGeometry(fit * 0.52, 48),
    new THREE.MeshBasicMaterial({ color: opts.rim || 0x8b6ff0,
      transparent: true, opacity: 0.22, depthWrite: false }));
  glow.rotation.x = -Math.PI / 2;
  glow.position.y = -size.y / 2 - fit * 0.04;
  scene.add(glow);
  let yaw = opts.yaw ?? 0.5, targetYaw = yaw, dragging = false;
  const lifecycle = new AbortController();
  const puppy=!renderer.cpu && opts.src?.split('?')[0]==='/static/models/item-puppy.glb'
    ? rigPuppy(model,canvas,lifecycle.signal,!reduced) : null;
  const initialYaw = yaw;
  let manual = false;
  const controls = createItemControls(direction => {
    if (dragging) return;
    manual = true;
    if (direction) targetYaw += direction * Math.PI / 6;
    else targetYaw = yaw + Math.atan2(Math.sin(initialYaw - yaw), Math.cos(initialYaw - yaw));
  });
  itemControls.set(canvas, controls);
  placeItemControls(canvas);
  bindTurn(canvas, lifecycle.signal, () => {
    dragging = true;
    targetYaw = yaw;
  }, delta => { targetYaw += delta; }, () => {
    dragging = false;
    manual = true;
  });
  const resize = () => {
    const w = canvas.clientWidth || 300, h = canvas.clientHeight || 300;
    const dpr = Math.min(devicePixelRatio || 1, 1.5);
    renderer.setSize(w, h, false);
    renderer.setPixelRatio(dpr);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  resize();
  const ro = new ResizeObserver(resize); ro.observe(canvas);
  let visible = true, stopped = false;
  const io = new IntersectionObserver(
    (es) => { visible = es[0].isIntersecting; }, { threshold: 0.05 });
  io.observe(canvas);
  const t0 = performance.now();
  let lastFrame = t0;
  const frame = (now) => {
    if (stopped) return;
    if (!visible || document.hidden) {
      // Поза екраном/у фоні не крутимо rAF 60 разів на секунду заради
      // пропуску кадру: перевірка видимості — раз на 250 мс таймером.
      setTimeout(() => { if (!stopped) requestAnimationFrame(frame); }, 250);
      return;
    }
    requestAnimationFrame(frame);
    const t = (now - t0) / 1000;
    const dt = THREE.MathUtils.clamp((now - lastFrame) / 1000, 0, 0.05);
    lastFrame = now;
    if (renderer.cpu && !renderer.dirty && yaw === targetYaw && renderer.drawn) return;
    renderer.drawn = true;
    const idle = !renderer.cpu && !reduced && !manual && !dragging;
    if (puppy) puppy(dt);
    else if (idle) targetYaw += 0.21 * dt;
    yaw = renderer.cpu || reduced || Math.abs(targetYaw - yaw) < 0.001
      ? targetYaw : THREE.MathUtils.damp(yaw, targetYaw, dragging ? 35 : 19, dt);
    holder.rotation.y = yaw;
    holder.position.y = !idle || puppy ? 0 : Math.sin(t * 1.6) * fit * 0.02;
    holder.rotation.z = !idle || puppy ? 0 : Math.sin(t * 0.9) * 0.015;
    const pulse = !idle ? 0.2 : 0.18 + Math.sin(t * 2.2) * 0.07;
    glow.material.opacity = pulse;
    const s = 1 + (!idle ? 0 : Math.sin(t * 2.2) * 0.05);
    glow.scale.set(s, s, 1);
    renderer.render(scene, camera);
  };
  requestAnimationFrame(frame);
  canvas.dataset.item3dReady = '1';
  return { stop: () => { stopped = true; lifecycle.abort(); io.disconnect(); ro.disconnect();
             controls.remove(); itemControls.delete(canvas);
             scene.traverse((o) => { o.geometry?.dispose?.();
               o.material?.dispose?.(); });
             wardrobeTextures.forEach(texture => texture.dispose());
             renderer.dispose(); renderer.forceContextLoss?.(); } };
}

// Keep the seam fixed and rotate the original skinned bones, never the photo.
// The front-facing model's anatomical right arm is on the left of the image.
function hoodiePose(root) {
  const sides = ['r','l'].map(side =>
    ['upperarm_', 'lowerarm_'].map(prefix => {
      const bone = root.getObjectByName(prefix + side);
      const end = root.getObjectByName((prefix === 'upperarm_' ? 'lowerarm_' : 'hand_') + side);
      return {bone, rest:bone.quaternion.clone(), axis:end.position.clone().normalize()};
    }));
  function aim({bone,axis}, angle, depth) {
    const parent = bone.parent.getWorldQuaternion(new THREE.Quaternion());
    const target = new THREE.Vector3(Math.sin(angle), -Math.cos(angle), depth)
      .normalize().applyQuaternion(parent.invert());
    const initial = axis.clone().applyQuaternion(bone.quaternion);
    bone.quaternion.premultiply(new THREE.Quaternion().setFromUnitVectors(initial, target));
  }
  return arms => {
    sides.forEach(([upper, lower], i) => {
      upper.bone.quaternion.copy(upper.rest);
      lower.bone.quaternion.copy(lower.rest);
      const arm = arms?.[i];
      if (!Number.isFinite(arm?.upper)) return;
      const sign = i ? 1 : -1;
      // Keep the sleeve outside the torso and within the fitting viewport.
      const angle = sign * THREE.MathUtils.clamp(sign * arm.upper, .06, 1.05);
      aim(upper, angle, .12);
      if (Number.isFinite(arm.lower)) {
        const bend = THREE.MathUtils.clamp(arm.lower - angle, -1.85, 1.85);
        aim(lower, angle + bend, .25 + .38 * Math.abs(bend));
      }
    });
  };
}

// Render only the selected item. Camera frames and local photos stay on the 2D canvas.
export function createTryOnRenderer() {
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' });
  renderer.setSize(512, 512, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-0.18, 0.18, 0.18, -0.18, 0.01, 2);
  camera.position.z = 1;
  const key = new THREE.DirectionalLight(0xfff0dd, 2.5);
  key.position.set(-2, 4, 3);
  const rim = new THREE.DirectionalLight(0xd4bbff, 3.2);
  rim.position.set(2, 1, -2);
  scene.add(key, rim, new THREE.HemisphereLight(0xfff6ff, 0x9984b7, 1.5));
  const pivot = new THREE.Group();
  scene.add(pivot);
  // Approximate the head behind the lenses so the far temple or ear cup
  // disappears behind the face on rotation. No facial mesh is collected.
  const mask = new THREE.Mesh(new THREE.SphereGeometry(1,32,24),
    new THREE.MeshBasicMaterial({colorWrite:false}));
  mask.scale.set(0.073, 0.112, 0.089);
  mask.position.set(0, -0.009, -0.082);
  mask.renderOrder = -1;
  pivot.add(mask);
  const snapshot = document.createElement('canvas');
  snapshot.width = snapshot.height = 512;
  const ctx = snapshot.getContext('2d');
  let model, previousKind, previousColor, previousYaw, previousArms;
  function disposeMesh(root) {
    const materials = new Set();
    root.traverse(obj => {
      if (!obj.isMesh) return;
      obj.geometry.dispose();
      materials.add(obj.material);
    });
    materials.forEach(m => m.dispose());
    root.removeFromParent();
  }
  const garments = new Map();
  let disposed = false;
  function detach() {
    if (garments.has(previousKind)) model.removeFromParent();
    else disposeMesh(model);
  }
  function fitGarment(kind, root) {
    const shell = new THREE.MeshStandardMaterial({vertexColors:kind === 'studio', roughness: 0.92, side: THREE.DoubleSide});
    shadeFabric(shell);
    root.traverse(obj => {
      if (!obj.isMesh) return;
      obj.material.dispose();
      obj.material = shell;
    });
    const box = new THREE.Box3().setFromObject(root);
    const size = box.getSize(new THREE.Vector3());
    const fit = new THREE.Group();
    root.position.sub(box.getCenter(new THREE.Vector3()));
    fit.add(root);
    fit.scale.setScalar(0.335 / Math.max(size.x, size.y, size.z));
    if (kind === 'hoodie') fit.userData.pose = hoodiePose(root);
    fit.userData.shell = shell;
    garments.set(kind, fit);
  }
  function clearStudio() {
    const old = garments.get('studio');
    if (!old) return;
    if (model === old) {
      model = null;
      previousKind = null;
    }
    disposeMesh(old);
    garments.delete('studio');
  }
  return {
    hasGarment(kind) { return garments.has(kind); },
    clearStudio,
    setStudio(bytes) {
      // Validate the replacement before releasing the current fitting.
      const root = studioMesh(bytes);
      clearStudio();
      fitGarment('studio', root);
    },
    async prepareGarment(kind, url) {
      if (garments.has(kind)) return;
      const loader = new GLTFLoader();
      loader.setMeshoptDecoder(MeshoptDecoder);
      const {scene: root} = await loader.loadAsync(url);
      if (disposed) return disposeMesh(root);
      fitGarment(kind, root);
    },
    render(kind, color, yaw, arms) {
      if (renderer.getContext().isContextLost()) throw new Error('WebGL context lost');
      if (previousKind === kind && previousColor === color && yaw === previousYaw && arms === previousArms) return snapshot;
      if (previousKind !== kind) {
        if (model) detach();
        mask.visible = !garments.has(kind);
        model = garments.get(kind) || makeHeadwear(kind, color);
        previousColor = null;
        pivot.add(model);
        previousKind = kind;
      }
      if (previousColor !== color) model.userData.shell.color.set(color);
      previousColor = color;
      previousYaw = yaw;
      previousArms = arms;
      if (model.userData.pose) {
        pivot.rotation.y = 0;
        model.userData.pose(arms);
      }
      pivot.rotation.y = yaw;
      renderer.render(scene, camera);
      ctx.clearRect(0, 0, 512, 512);
      ctx.drawImage(renderer.domElement, 0, 0);
      return snapshot;
    },
    dispose() {
      disposed = true;
      if (model) detach();
      garments.forEach(disposeMesh);
      garments.clear();
      disposeMesh(mask);
      snapshot.width = snapshot.height = 0;
      renderer.dispose();
      renderer.forceContextLoss();
    }
  };
}
