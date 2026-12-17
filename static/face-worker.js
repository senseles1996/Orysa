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
  const [model, wasm] = await Promise.all([
    verified("face_landmarker.task", "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"),
    verified("face-wasm-1.4.0.wasm", "14066d89e6339d0a5957754adb33f95e2e8b68a1276183d77dc7125e360cf48f"),
    verified("face-wasm-1.4.0.js", "046d9379701c7dfe637daa64abfa9a7202b5600ce1ea59a8fed86a57bb7a35e7"),
    verified("face-vision-1.4.0.js", "17897aaa970254b67480e15e574a07eefff881b837e64e686e0b09ccd1db80e6")
  ]);
  const {FaceLandmarker} = await import(asset("face-vision-1.4.0.js"));
  // Serve an in-memory copy to Emscripten. Never fall through to a URL.
  const binary = asset("face-wasm-1.4.0.wasm");
  self.fetch = async (url, options) => {
    if (String(url) === binary && (!options?.method || options.method === "GET"))
      return new Response(wasm, {headers:{"Content-Type":"application/wasm"}});
    throw new TypeError("Offline analysis");
  };
  await import(asset("photo3d.js"));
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
  const cx = (x(234) + x(454)) / 2, cy = (y(10) + y(152)) / 2;
  const width = Math.abs(x(454) - x(234)), height = y(152) - y(10);
  if (width < 60 || height < 75 || Math.abs(x(1) - cx) > width * .19 ||
      Math.abs(y(33) - y(263)) > width * .19 ||
      Math.abs(y(1) - cy) > height * .23 ||
      Math.abs(points[234].z - points[454].z) * w > width * .42)
    return {state:"quality"};
  const dx = Math.min(width, cx, w - cx);
  const dy = Math.min(height * 1.08, cy, h - cy);
  if (dx < width / 2 || dy < height / 2) return {state:"quality"};
  const canvas = new OffscreenCanvas(128, 128);
  let pixels;
  try {
    const ctx = canvas.getContext("2d", {willReadFrequently:true});
    ctx.drawImage(bitmap, cx-dx, cy-dy, dx*2, dy*2, 0,0,128,128);
    pixels = ctx.getImageData(0,0,128,128).data;
    let light = 0;
    for (let row = 48; row < 80; row++) for (let col = 48; col < 80; col++) {
      const i = 4 * (row * 128 + col);
      light += (pixels[i] + 2 * pixels[i+1] + pixels[i+2]) / 4;
    }
    if (light / 1024 < 24 || light / 1024 > 245) return {state:"quality"};
    const shape = self.faceMath.proportionsFromLandmarks(points, w, h);
    if (!shape) return {state:"quality"};
    const colors = self.faceMath.estimateFromPixels(pixels, 128, 128, palettes);
    const {face_width, face_length, jaw_width, cheek_full} = shape;
    return {state:"single", estimate:{...colors, face_width, face_length, jaw_width,
      cheek_full, face_found:true, source:"mediapipe-on-device"}};
  } finally {
    pixels?.fill(0);
    canvas.width = canvas.height = 0;
  }
}
