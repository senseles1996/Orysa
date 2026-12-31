// The normal post picker and the manual editor share one on-device encoder.
// Never submit on completion. The existing form keeps its privacy, CSRF and draft rules.
(() => {
  const MiB = 1024 * 1024, limit = 25 * MiB;
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const size = file => (file.size / MiB).toFixed(1);
  const needsConversion = file => /\.mov$/i.test(file.name) || file.type === "video/quicktime";
  const isVideo = file => /\.(mov|mp4|webm)$/i.test(file.name) || /^video\/(mp4|webm|quicktime)$/i.test(file.type);
  const supported = !!(window.Worker && window.DataTransfer && window.VideoEncoder && window.VideoDecoder);
  const timeline = !!(window.MediaRecorder && window.AudioContext && HTMLCanvasElement.prototype.captureStream);
  const workerUrl = new URL("local-video-worker.js", document.currentScript.src);
  workerUrl.search = new URL(document.currentScript.src).search;

  for (const input of document.querySelectorAll('.composer-form input[type="file"][name="image"]')) {
    const form = input.form;
    const box = form.querySelector(".attachment-preview");
    if (!box) continue;
    if (supported || (timeline && window.DataTransfer && window.HTMLDialogElement)) {
      input.accept += ",video/quicktime,.mov";
      input.dataset.localMov = "1";
    }
    const edit = form.querySelector('[data-testid="video-edit"]');
    const status = document.createElement("small");
    status.setAttribute("role", "status");
    status.dataset.testid = "video-compression";
    const action = document.createElement("button");
    action.type = "button";
    action.className = "btn btn-secondary";
    action.dataset.testid = "video-compression-action";
    let job;

    function stop() {
      if (job) {
        clearTimeout(job.timer);
        job.worker?.terminate();
        job = null;
        if (edit) edit.disabled = false;
      }
      action.onclick = null;
      action.remove();
      status.remove();
    }

    function note(message, label, callback) {
      status.textContent = message;
      box.append(status);
      if (callback) {
        action.textContent = label;
        action.onclick = callback;
        box.append(action);
      }
    }

    function replace(file) {
      const transfer = new DataTransfer();
      transfer.items.add(file);
      input.files = transfer.files;
      if (input.files[0]?.size !== file.size) throw Error("File assignment failed");
      input.dispatchEvent(new CustomEvent("change", {bubbles: true, detail: {orysaVideoReady: true}}));
    }

    function prepare(event) {
      stop();
      const file = input.files[0];
      if (!file?.size || event.detail?.orysaVideoReady) return;
      if (!isVideo(file)) {
        if (file.type.startsWith("video/")) {
          const unsupported = t("Обери MP4, MOV або WebM.", "Choose MP4, MOV or WebM.");
          input.setCustomValidity(unsupported);
          note(unsupported);
        }
        return;
      }
      const required = needsConversion(file) || file.size > limit;
      if (!required && (file.size < 4 * MiB || !supported)) return;
      const retry = t("Обери коротший MP4 або WebM до 25 МіБ.", "Choose a shorter MP4 or WebM up to 25 MiB.");
      const unchanged = t("Залишено оригінал.", "Original retained.");
      const invalid = message => {
        input.setCustomValidity(message);
        if (file.size <= 1e9 && edit && (supported || timeline)) {
          note(message, t("Відкрити монтаж", "Open editor"), () => edit.click());
        } else note(message);
      };
      // app.js has already rendered its preview or the server-size warning.
      const hint = box.querySelector("small");
      if (hint && required) hint.textContent = "";
      if (file.size > 1e9) {
        invalid(t("Обери відео до 1 ГБ.", "Choose a video up to 1 GB."));
        return;
      }
      if (!supported) {
        invalid(t("Автоматичне стиснення недоступне. ", "Automatic compression unavailable. ") + retry);
        return;
      }

      const active = job = {};
      const current = () => job === active && input.files[0] === file;
      const fallback = message => {
        if (!current()) return;
        stop();
        if (required) {
          invalid(message + " " + retry);
        } else {
          input.setCustomValidity("");
          note(message + " " + unchanged);
        }
      };
      const pending = t("Стиснення на пристрої…", "Compressing on device…");
      const failed = t("Не вдалося стиснути відео.", "Could not compress video.");
      input.setCustomValidity(pending);
      if (edit) edit.disabled = true;
      active.cancel = () => fallback(t("Стиснення скасовано.", "Compression canceled."));
      note(pending, t("Скасувати", "Cancel"), active.cancel);
      try {
        const worker = active.worker = new Worker(workerUrl, {type: "module"});
        active.timer = setTimeout(() => fallback(failed), 600000);
        worker.onmessageerror = worker.onerror = () => fallback(failed);
        worker.onmessage = ({data}) => {
          if (!current()) return;
          if (data.error) return fallback(uk ? data.error :
            data.error.includes("180") ? "Select up to 180 seconds in the editor." : failed);
          if (data.keep && !required) return fallback(t("Відео вже оптимізоване.", "Already optimized."));
          if ("progress" in data) {
            status.textContent = pending + " " + Math.round(data.progress * 100) + "%";
            return;
          }
          const {blob, metrics} = data;
          if (!blob?.size || blob.size > limit || !metrics || !/^video\/(mp4|webm)$/.test(blob.type)) {
            return fallback(failed);
          }
          // Re-encoding a small clip can make it larger, especially with VBR.
          if (!required && blob.size > file.size * 0.95) {
            return fallback(t("Без помітної економії.", "No significant savings."));
          }
          const result = new File([blob], "orysa." + blob.type.split("/")[1], {type: blob.type});
          try {
            replace(result); // The change handler synchronously releases the worker.
          } catch { return fallback(failed); }
          const info = size(file) + " → " + size(result) + t(" МіБ · ", " MiB · ") +
            metrics.width + " × " + metrics.height;
          if (required) return note(info);
          note(info, t("Повернути оригінал", "Restore original"), () => {
            try { replace(file); } catch { status.textContent = retry; }
          });
        };
        const webm = !!document.createElement("video").canPlayType('video/webm; codecs="vp9,opus"');
        worker.postMessage({file, fmt: "mp4", start: 0, end: null, rate: 0, auto: true, webm});
      } catch { fallback(failed); }
    }
    input.addEventListener("change", prepare);
    form.addEventListener("submit", event => { if (job) event.preventDefault(); }, true);
    form.addEventListener("reset", () => queueMicrotask(stop));
    form.closest("dialog")?.addEventListener("close", () => job?.cancel());
    window.addEventListener("pagehide", () => job?.cancel());
    // app.js rebuilds the preview and resets validity on back/forward restoration.
    window.addEventListener("pageshow", event => {
      const file = input.files[0];
      if (event.persisted && file && isVideo(file) && (needsConversion(file) || file.size > limit)) {
        input.setCustomValidity(status.textContent || t("Потрібна конвертація відео.", "Convert this video before posting."));
      }
    });
  }
})();
