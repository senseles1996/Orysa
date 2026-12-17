// The preview, captured file and outgoing WebRTC track share one rendered frame.
const tr = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
function button(label, fn) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = label;
  b.addEventListener("click", fn);
  return b;
}

export async function openCamera(signal, notify, ended) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", {alpha:false});
  const controls = document.createElement("div");
  controls.className = "lens-tools";
  let camera, facing = "user", angle = 0, flip = false, frame, output;
  const pending = new Set();
  function release(video) {
    video.srcObject?.getTracks().forEach(t => t.stop());
    video.srcObject = null;
    pending.delete(video);
  }
  function stop() {
    cancelAnimationFrame(frame);
    for (const video of pending) release(video);
    output?.getTracks().forEach(t => t.stop());
    controls.remove();
  }
  signal.throwIfAborted();
  signal.addEventListener("abort", stop, {once:true});

  async function use(side, exact) {
    const video = document.createElement("video");
    video.muted = video.playsInline = true;
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      video:{facingMode:exact ? {exact:side} : side, width:{ideal:960}, frameRate:{ideal:24}}, audio:false
    });
    pending.add(video);
    try {
      signal.throwIfAborted();
      await video.play();
      signal.throwIfAborted();
      const track = video.srcObject.getVideoTracks()[0];
      if (track.readyState !== "live" || !video.videoWidth) throw new Error("Camera unavailable");
      track.onended = () => { if (!signal.aborted && camera === video) ended(); };
      track.onunmute = () => {
        if (!signal.aborted && camera === video) video.play().catch(ended);
      };
      if (camera) release(camera);
      camera = video;
      facing = track.getSettings().facingMode || side;
    } catch (error) {
      release(video);
      throw error;
    }
  }
  const swap = button(tr("Змінити", "Switch"), async () => {
    swap.disabled = true;
    const side = facing === "user" ? "environment" : "user";
    try {
      try { await use(side, true); }
      catch (error) {
        if (signal.aborted || !["NotReadableError", "AbortError"].includes(error.name)) throw error;
        // Some phones only allow one camera at a time.
        release(camera);
        try { await use(side, true); }
        catch (retryError) {
          if (!signal.aborted) await use(facing, false);
          throw retryError;
        }
      }
    } catch {
      if (!signal.aborted && !camera.srcObject) ended();
      else if (!signal.aborted) notify(tr("Інша камера недоступна", "Other camera unavailable"));
    }
    finally { swap.disabled = false; }
  });
  swap.setAttribute("aria-label", tr("Змінити камеру", "Switch camera"));
  const mirror = button(tr("Дзеркало", "Mirror"), () => {
    flip = !flip;
    mirror.setAttribute("aria-pressed", String(flip));
  });
  mirror.setAttribute("aria-pressed", "false");
  const rotate = button("↻ 90°", () => { angle = (angle + 1) % 4; });
  rotate.setAttribute("aria-label", tr("Повернути на 90°", "Rotate 90°"));
  const filter = document.createElement("select");
  filter.setAttribute("aria-label", tr("Фільтр", "Filter"));
  filter.add(new Option(tr("Оригінал", "Original"), ""));
  filter.add(new Option(tr("Тепло", "Warm"), "#ff9737"));
  filter.add(new Option(tr("Прохолода", "Cool"), "#568eff"));
  filter.add(new Option(tr("Бузок", "Lilac"), "#b173ff"));
  filter.add(new Option(tr("Чорно-білий", "Mono"), "#888888"));
  controls.append(swap, mirror, rotate, filter);
  let last = -Infinity;
  function draw(time) {
    if (signal.aborted) return;
    frame = requestAnimationFrame(draw);
    if (!camera.srcObject || camera.readyState < 2 || time - last < 39) return;
    last = time;
    const w = camera.videoWidth, h = camera.videoHeight;
    if (!w || !h) return;
    const width = angle % 2 ? h : w, height = angle % 2 ? w : h;
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    ctx.save();
    ctx.translate(width / 2, height / 2);
    ctx.scale(flip ? -1 : 1, 1);
    ctx.rotate(angle * Math.PI / 2);
    ctx.drawImage(camera, -w / 2, -h / 2);
    ctx.restore();
    if (filter.value) {
      ctx.save();
      ctx.globalCompositeOperation = "color";
      ctx.globalAlpha = filter.value === "#888888" ? 1 : 0.23;
      ctx.fillStyle = filter.value;
      ctx.fillRect(0, 0, width, height);
      ctx.restore();
    }
  }
  await use(facing, false);
  signal.throwIfAborted();
  draw(performance.now());
  return {canvas, controls, rotate, stream:() => output ||= canvas.captureStream(24)};
}

export async function composeCamera(input) {
  const dialog = document.createElement("dialog");
  dialog.className = "lens-dialog";
  dialog.setAttribute("aria-label", tr("Камера", "Camera"));
  const session = new AbortController();
  const {signal} = session;
  const status = document.createElement("div");
  status.setAttribute("role", "status");
  const notify = text => { status.textContent = text; };
  const close = () => {
    session.abort();
    dialog.close();
    dialog.remove();
  };
  const cancel = button(tr("Закрити", "Close"), close);
  dialog.append(status, cancel);
  document.body.append(dialog);
  dialog.addEventListener("cancel", close);
  window.addEventListener("pagehide", close, {signal});
  document.addEventListener("visibilitychange", () => { if (document.hidden) close(); }, {signal});
  dialog.showModal();
  function attach(blob) {
    if (signal.aborted) return;
    if (!blob?.size) return notify(tr("Не вдалося зберегти", "Could not save"));
    const ext = blob.type.startsWith("image") ? "jpg" : blob.type.includes("mp4") ? "mp4" : "webm";
    const files = new DataTransfer();
    files.items.add(new File([blob], "Orysa." + ext, {type:blob.type.split(";")[0]}));
    input.files = files.files;
    input.dispatchEvent(new Event("change", {bubbles:true}));
    close();
  }
  try {
    const camera = await openCamera(signal, notify, close);
    signal.throwIfAborted();
    const photo = button(tr("Фото", "Photo"), () => camera.canvas.toBlob(attach, "image/jpeg", 0.92));
    dialog.prepend(camera.canvas, camera.controls);
    dialog.insertBefore(photo, cancel);
    const format = ["video/mp4", "video/webm"].find(m => window.MediaRecorder?.isTypeSupported(m));
    if (!format || !camera.canvas.captureStream) return;
    let recorder;
    const record = button(tr("Відео без звуку", "Silent video"), () => {
      if (recorder) {
        if (recorder.state === "recording") recorder.stop();
        return;
      }
      try {
        recorder = new MediaRecorder(camera.stream(), {mimeType:format, videoBitsPerSecond:2500000});
        const parts = [];
        recorder.ondataavailable = e => parts.push(e.data);
        recorder.onstop = () => attach(new Blob(parts, {type:format}));
        recorder.start();
        photo.disabled = true;
        camera.rotate.disabled = true;
        record.textContent = tr("Зупинити", "Stop");
        const limit = setTimeout(() => record.click(), 30000);
        signal.addEventListener("abort", () => {
          clearTimeout(limit);
          if (recorder.state === "recording") recorder.stop();
        }, {once:true});
        notify(tr("Запис до 30 с", "Recording up to 30 s"));
      } catch {
        recorder = null;
        notify(tr("Запис недоступний", "Recording unavailable"));
      }
    });
    dialog.insertBefore(record, cancel);
  } catch {
    if (!signal.aborted) notify(tr("Перевірте доступ до камери", "Check camera access"));
  }
}
