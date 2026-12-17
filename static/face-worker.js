// A single IMAGE inference per dedicated worker. No browser storage or network
// capability is needed by the SDK, including its optional metrics transports.
const read = self.fetch.bind(self);
self.fetch = async () => { throw new TypeError("Offline analysis"); };
const asset = name => new URL("/static/" + name + "?v=face-1.4.0-cfb66f4", location.origin).href;

async function verified(name, expected) {
  const response = await read(asset(name), {mode:"same-origin", credentials:"omit", redirect:"error"});
  if (!response.ok) throw Error("Asset unavailable");
  const bytes = await response.arrayBuffer();
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  if (Array.from(hash, x => x.toString(16).padStart(2,"0")).join("") !== expected)
    throw Error("Asset mismatch");
  return new Uint8Array(bytes);
}

async function init() {
  const [model, module] = await Promise.all([
    verified("face_landmarker.task", "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"),
    verified("face-wasm-1.4.0.wasm", "14066d89e6339d0a5957754adb33f95e2e8b68a1276183d77dc7125e360cf48f").then(bytes => WebAssembly.compile(bytes)),
    verified("face-wasm-1.4.0.js", "046d9379701c7dfe637daa64abfa9a7202b5600ce1ea59a8fed86a57bb7a35e7"),
    verified("face-vision-1.4.0.js", "17897aaa970254b67480e15e574a07eefff881b837e64e686e0b09ccd1db80e6")
  ]);
  const {FaceLandmarker} = await import(asset("face-vision-1.4.0.js"));
  // Emscripten accepts a precompiled module. Keep fetch closed throughout
  // SDK startup and avoid retaining another 14 MiB Response per analysis.
  self.Module = {
    instantiateWasm(imports, receive) {
      receive(new WebAssembly.Instance(module, imports));
    }
  };
  await import("/static/photo3d.js" + location.search);
  const task = await FaceLandmarker.createFromOptions({
    wasmLoaderPath:asset("face-wasm-1.4.0.js"),
    wasmBinaryPath:asset("face-wasm-1.4.0.wasm"),
    crossOriginStorage:false
  }, {
    baseOptions:{modelAssetBuffer:model, delegate:"CPU"},
    runningMode:"IMAGE", numFaces:2, outputFaceBlendshapes:false,
    outputFacialTransformationMatrixes:false
  });
  self.onmessage = ({data:{bitmap, palettes}}) => {
    let result = {state:"unavailable"};
    try {
      const faces = task.detect(bitmap).faceLandmarks;
      if (!faces.length) result = {state:"none"};
      else if (faces.length > 1) result = {state:"multiple"};
      else result = measure(faces[0], bitmap, palettes);
    } catch { /* Only a typed status crosses the worker boundary. */ }
    finally {
      bitmap.close();
      task.close();
    }
    self.postMessage(result);
    self.close();
  };
  self.postMessage({state:"ready"});
}
init().catch(() => self.postMessage({state:"unavailable"}));

// Reject strong perspective instead of treating foreshortening as anatomy.
// These conservative quality gates are heuristics, not identity features.
function measure(points, bitmap, palettes) {
  const {width:w, height:h} = bitmap;
  const x = i => points[i].x * w, y = i => points[i].y * h;
  // Evaluate pitch and yaw in the face's coordinate frame. Roll alone
  // should not move the nose relative to the cheeks or shift the hair sample.
  const angle = Math.atan2(y(263) - y(33), x(263) - x(33));
  const cos = Math.cos(angle), sin = Math.sin(angle);
  const u = i => x(i) * cos + y(i) * sin;
  const v = i => y(i) * cos - x(i) * sin;
  const cx = (u(234) + u(454)) / 2, cy = (v(10) + v(152)) / 2;
  const width = u(454) - u(234), height = v(152) - v(10);
  if (Math.abs(angle) > Math.PI / 6 || width < 60 || height < 75 ||
      Math.abs(u(1) - cx) > width * .19 || Math.abs(v(1) - cy) > height * .23 ||
      Math.abs(points[234].z - points[454].z) * w > width * .42 ||
      [10,152,234,454,172,397].some(i => x(i)<0 || x(i)>=w || y(i)<0 || y(i)>=h))
    return {state:"quality"};
  const canvas = new OffscreenCanvas(128, 128);
  let pixels;
  try {
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    // Keep scale relative to the head, independent of the frame edges.
    ctx.translate(64, 64);
    ctx.scale(64 / width, 64 / (height * 1.08));
    ctx.translate(-cx, -cy);
    ctx.rotate(-angle);
    ctx.drawImage(bitmap, 0, 0);
    pixels = ctx.getImageData(0,0,128,128).data;
    // Compare aligned halves before mapping colors. A global average can
    // hide deep side shadows. Require both relative and absolute contrast.
    let left = 0, right = 0;
    for (let row = 48; row < 80; row++) for (let col = 48; col < 80; col++) {
      const i = 4 * (row * 128 + col);
      const light = (pixels[i] + 2 * pixels[i+1] + pixels[i+2]) / 4;
      if (col < 64) left += light;
      else right += light;
    }
    left /= 512;
    right /= 512;
    const mean = (left + right) / 2;
    if (mean < 24 || mean > 245 ||
        (Math.abs(left - right) > 32 && Math.min(left, right) < .55 * Math.max(left, right)))
      return {state:"quality"};
    const shape = self.faceMath.proportionsFromLandmarks(points, w, h);
    if (!shape) return {state:"quality"};
    const {skin_tone, hair_color, hair_style} = self.faceMath.appearance(pixels, 128, 128, palettes, true);
    const {face_width, face_length, jaw_width, cheek_full} = shape;
    return {state:"single", estimate:{skin_tone, hair_color, hair_style, face_width, face_length, jaw_width,
      cheek_full, face_found:true, source:"mediapipe-on-device"}};
  } finally {
    pixels?.fill(0);
    canvas.width = canvas.height = 0;
  }
}
