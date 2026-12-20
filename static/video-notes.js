// Private clips use the same authenticated attachment route as photos.
(() => {
  const chat = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const menu = document.querySelector(".attach-menu");
  if (!chat || !menu || !window.HTMLDialogElement) return;
  const uk = document.documentElement.lang === "uk";
  const t = (ua, en) => uk ? ua : en;
  const title = t("Відеокружечок", "Video note");
  const playLabel = t("Відтворити", "Play");
  const pauseLabel = t("Призупинити", "Pause");
  const clock = seconds => Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
  const glyph = '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M10 8l6 4-6 4z"/></svg>';
  function button(cls, label) {
    const node = document.createElement("button");
    node.type = "button";
    node.className = cls;
    node.textContent = label;
    return node;
  }
  function pauseAll(except) {
    for (const media of chat.querySelectorAll("audio,video.chat-circle-video")) {
      if (media !== except && !media.paused) media.pause();
    }
  }
  chat.addEventListener("play", e => pauseAll(e.target), true);
  // Keep history lightweight. Fetch the first frame only near the viewport.
  const observer = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (isIntersecting && target.preload === "none") target.preload = "metadata";
      if (!isIntersecting) target.pause();
    }
  });
  function enhance(video) {
    if (!video.controls) return;
    const wrap = video.parentElement;
    wrap.classList.add("note-disc");
    video.controls = false;
    video.tabIndex = -1;
    const action = button("note-playback", "");
    const duration = document.createElement("span");
    duration.className = "note-duration";
    duration.textContent = video.getAttribute("aria-label").split(" · ")[1] || "";
    wrap.append(action, duration);
    function sync() {
      const label = video.paused ? playLabel : pauseLabel;
      action.setAttribute("aria-label", label + " · " + video.getAttribute("aria-label"));
      action.classList.toggle("playing", !video.paused);
      if (Number.isFinite(video.duration)) {
        duration.textContent = clock(Math.ceil(video.ended ? video.duration : video.duration - video.currentTime));
        wrap.style.setProperty("--progress", video.ended ? "0turn" : (video.currentTime / video.duration || 0) + "turn");
      }
    }
    for (const event of ["timeupdate","play","pause","ended","loadedmetadata"]) video.addEventListener(event,sync);
    action.onclick = () => {
      if (!video.paused) return video.pause();
      if (video.error) video.load();
      video.play().catch(err => {
        if (err.name !== "AbortError") showToast(t("Не вдалося відтворити відео", "Could not play video"), "error");
      });
    };
    sync();
    if (observer) observer.observe(video);
    else video.preload = "metadata";
  }
  const selector = "video.chat-circle-video";
  chat.querySelectorAll(selector).forEach(enhance);
  new MutationObserver(records => {
    for (const record of records) {
      for (const node of record.addedNodes) node.querySelectorAll?.(selector).forEach(enhance);
      for (const node of record.removedNodes) node.querySelectorAll?.(selector).forEach(video => {
        if (!video.isConnected) { video.pause(); observer?.unobserve(video); }
      });
    }
  }).observe(chat,{childList:true,subtree:true});

  const editor = document.querySelector(".message-form #reply-box");
  if (editor) {
    const compact = matchMedia("(max-width: 420px)");
    const original = editor.placeholder;
    const fit = () => { editor.placeholder = compact.matches ? t("Текст","Text") : original; };
    compact.addEventListener?.("change", fit);
    fit();
  }
  const root = document.querySelector(".circle-recorder");
  if (!root) return;
  const shortcut = root.querySelector("#circle-record");
  shortcut.className = "chat-icon chat-circle-trigger";
  shortcut.replaceChildren(shortcut.querySelector("svg"));
  shortcut.setAttribute("aria-label", title);
  shortcut.setAttribute("aria-haspopup","dialog");
  shortcut.title = title;
  document.querySelector(".message-form .chat-audio")?.before(shortcut);
  const trigger = button("attach-option note-open", title);
  const badge = document.createElement("span");
  badge.className = "attach-ic";
  badge.innerHTML = glyph;
  trigger.prepend(badge);
  menu.querySelector(".attach-options").prepend(trigger);
  const sheet = document.createElement("dialog");
  sheet.className = "note-studio";
  sheet.setAttribute("aria-label", title);
  sheet.innerHTML = '<header><strong></strong><button type="button" class="note-close">×</button></header>' +
    '<div class="note-lens"></div>' +
    '<div class="note-meter"><time></time> / 1:00</div><small role="status"></small><footer></footer>';
  document.body.append(sheet);
  const $ = sel => sheet.querySelector(sel);
  $("strong").textContent = title;
  const close = $(".note-close");
  close.setAttribute("aria-label", t("Закрити", "Close"));
  const lens = root.querySelector(".circle-preview-video"), status = $("small");
  $(".note-lens").append(lens);
  root.remove();
  const replay = button("note-playback", "");
  $(".note-lens").append(replay);
  const flip = button("note-flip", t("Змінити камеру", "Flip camera"));
  const primary = button("note-primary", "");
  const redo = button("note-redo", t("Перезняти","Retake"));
  const cancel = button("note-cancel", t("Скасувати","Cancel"));
  $("footer").append(flip, cancel, redo, primary);
  const unavailable = t("Камера або мікрофон недоступні. Перевірте дозволи браузера.",
    "Camera or microphone unavailable. Check browser permissions.");
  const failed = t("Не вдалося підготувати запис. Спробуйте ще раз.", "Could not prepare recording. Try again.");
  const retry = t("Спробувати знову", "Try again");
  const limit = 10 * 1024 * 1024;
  let phase, generation = 0, facing, stream, recorder, deadline, timer, started, url, clip, receipt;
  function state(next, hint = "") {
    phase = next;
    sheet.dataset.phase = next;
    status.textContent = hint;
    close.disabled = next === "sending";
    flip.hidden = next !== "ready";
    cancel.hidden = next !== "recording";
    redo.hidden = replay.hidden = next !== "preview";
    primary.disabled = !["ready","recording","preview","error"].includes(next);
    primary.hidden = ["request","finishing","unsupported"].includes(next);
    primary.textContent = ({
      ready:t("Записати","Record"), recording:t("Зупинити","Stop"), error:retry,
      preview:t("Надіслати","Send"), sending:t("Надсилання…","Sending…")
    })[next] || "";
  }
  function release() {
    clearInterval(timer);
    clearTimeout(deadline);
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    lens.srcObject = null;
  }
  function clear() {
    generation++;
    if (recorder?.state === "recording") recorder.stop();
    recorder = null;
    release();
    lens.pause();
    lens.removeAttribute("src");
    lens.load();
    if (url) URL.revokeObjectURL(url);
    clip = url = receipt = null;
    lens.classList.remove("mirror");
    $(".note-lens").style.setProperty("--progress","0turn");
    $("time").textContent = "0:00";
  }
  function error(message) {
    clear();
    state("error", message);
  }
  async function camera() {
    clear();
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      state("unsupported", t("Запис відео недоступний у цьому браузері.", "Recording is unavailable in this browser."));
      return;
    }
    const token = generation;
    state("request", t("Відкриваємо камеру…","Opening camera…"));
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video:{facingMode:{ideal:facing}, width:{ideal:640},height:{ideal:640},frameRate:{ideal:24,max:30}},
        audio:{echoCancellation:true,noiseSuppression:true}
      });
      if (token !== generation || !sheet.open || document.hidden) {
        media.getTracks().forEach(track => track.stop());
        return;
      }
      stream = media;
      const direction = media.getVideoTracks()[0].getSettings().facingMode || facing;
      lens.classList.toggle("mirror", direction === "user");
      lens.muted = true;
      lens.srcObject = stream;
      for (const track of media.getTracks()) track.onended = () => {
        if (token === generation && media === stream) error(unavailable);
      };
      await lens.play();
      if (token === generation) state("ready", t("До 60 секунд зі звуком", "Up to 60 seconds with sound"));
    } catch {
      if (token === generation) error(unavailable);
    }
  }
  function tick() {
    const elapsed = Math.min(60,(performance.now() - started) / 1000);
    $("time").textContent = clock(Math.floor(elapsed));
    $(".note-lens").style.setProperty("--progress", elapsed / 60 + "turn");
  }
  function finish() {
    if (phase !== "recording") return;
    tick();
    state("finishing",t("Готуємо перегляд…","Preparing preview…"));
    if (recorder.state === "recording") recorder.stop();
    release();
  }
  function record() {
    const token = generation;
    const chunks = [];
    let bytes = 0;
    try {
      const mimeType = ["video/mp4","video/webm;codecs=vp8,opus","video/webm"]
        .find(type => MediaRecorder.isTypeSupported?.(type));
      const options = {videoBitsPerSecond:800000, audioBitsPerSecond:64000};
      if (mimeType) options.mimeType = mimeType;
      const rec = recorder = new MediaRecorder(stream,options);
      rec.onerror = () => { if (token === generation) error(failed); };
      rec.ondataavailable = ({data}) => {
        if (token !== generation || !data.size) return;
        chunks.push(data);
        bytes += data.size;
        if (bytes > limit * .9) finish();
      };
      rec.onstop = () => {
        if (token !== generation) return;
        release();
        recorder = null;
        if (!bytes || bytes > limit || performance.now()-started < 400) {
          return error(t("Запишіть відео від 1 до 60 секунд, до 10 МБ.", "Record 1–60 seconds, up to 10 MB."));
        }
        const type = (rec.mimeType || chunks[0].type).split(";")[0];
        clip = new File(chunks, type === "video/mp4" ? "note.mp4" : "note.webm", {type});
        receipt = newMessageId();
        lens.classList.remove("mirror");
        lens.muted = false;
        lens.src = url = URL.createObjectURL(clip);
        $(".note-lens").style.setProperty("--progress","0turn");
        state("preview", t("Перегляньте перед надсиланням", "Review before sending"));
        syncReplay();
        replay.focus({preventScroll:true});
      };
      rec.start(1000);
      started = performance.now();
      state("recording", t("Запис зі звуком","Recording with sound"));
      timer = setInterval(tick,100);
      deadline = setTimeout(finish,60000);
    } catch { error(failed); }
  }
  function syncReplay() {
    replay.classList.toggle("playing", !lens.paused);
    replay.setAttribute("aria-label", lens.paused ? playLabel : pauseLabel);
  }
  lens.onplay = lens.onpause = syncReplay;
  replay.onclick = () => lens.paused ? lens.play().catch(() => {status.textContent = failed;}) : lens.pause();
  async function send() {
    if (phase !== "preview" || !clip) return;
    const token = generation;
    if (!navigator.onLine) {
      status.textContent = t("Без мережі. Повторіть після підключення.", "Offline. Retry after reconnecting.");
      return;
    }
    lens.pause();
    state("sending");
    const body = new FormData();
    body.append("csrf_token",menu.dataset.csrf);
    body.append("circle","1");
    body.append("client_message_id",receipt);
    body.append("file",clip);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 60000);
    try {
      const response = await fetch(menu.dataset.action, {
        method:"POST",body,credentials:"same-origin",redirect:"error",headers:{Accept:"application/json"},signal:controller.signal
      });
      const result = await response.json();
      if (token !== generation) return;
      if (!response.ok || !result.ok || !Number.isSafeInteger(result.id) || result.id <= 0) {
        state("preview", result.error || T.requestError);
        return;
      }
      sheet.close();
      chat.dispatchEvent(new CustomEvent("chatattachment",{detail:result.id}));
    } catch {
      if (token === generation) state("preview",t("Надсилання не підтверджено. Можна повторити.", "Delivery unconfirmed. You can retry."));
    } finally { clearTimeout(timeout); }
  }
  let opener, startPoint;
  $(".note-lens").addEventListener("touchstart", event => {
    startPoint = phase === "recording" && event.touches.length === 1 ? event.touches[0] : null;
  },{passive:true});
  $(".note-lens").addEventListener("touchend", event => {
    const end = event.changedTouches[0];
    if (phase === "recording" && startPoint && end && Math.abs(end.clientX-startPoint.clientX)>72 &&
        Math.abs(end.clientY-startPoint.clientY)<45) sheet.close();
    startPoint = null;
  },{passive:true});
  trigger.onclick = shortcut.onclick = event => {
    opener = event.currentTarget === shortcut ? shortcut : menu.querySelector("summary");
    menu.open = false;
    if (sheet.open) return;
    pauseAll();
    facing = "user";
    sheet.showModal();
    camera();
  };
  flip.onclick = () => { facing = facing === "user" ? "environment" : "user"; camera(); };
  redo.onclick = camera;
  primary.onclick = () => {
    if (phase === "ready") record();
    else if (phase === "recording") finish();
    else if (phase === "error") camera();
    else if (phase === "preview") send();
  };
  cancel.onclick = close.onclick = () => { if (phase !== "sending") sheet.close(); };
  sheet.oncancel = e => { if (phase === "sending") e.preventDefault(); };
  sheet.onclose = () => {
    clear();
    opener?.focus({preventScroll:true});
  };
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) return;
    pauseAll();
    if (!sheet.open) return;
    if (phase === "recording") finish();
    else if (phase === "request" || phase === "ready") sheet.close();
    else lens.pause();
  });
  window.addEventListener("pagehide", () => {
    if (sheet.open) { clear(); sheet.close(); }
  });
})();
