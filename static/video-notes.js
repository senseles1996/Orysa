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
    const controls = document.createElement("span");
    controls.className = "note-controls";
    const seek = document.createElement("input");
    seek.type = "range";
    seek.min = "0";
    seek.max = "1000";
    seek.value = "0";
    seek.setAttribute("aria-label", t("Позиція відео", "Video position"));
    const rate = button("note-rate", "1×");
    controls.append(duration,seek,rate);
    wrap.append(action, controls);
    function updateRate() {
      rate.textContent = video.playbackRate + "×";
      rate.setAttribute("aria-label",t("Змінити швидкість, зараз ", "Change speed, currently ") + rate.textContent);
    }
    updateRate();
    rate.onclick = () => {
      video.defaultPlaybackRate = video.playbackRate = [1.25,1.5,2].find(n => n > video.playbackRate) || 1;
      updateRate();
    };
    video.addEventListener("ratechange", updateRate);
    seek.oninput = () => {
      if (Number.isFinite(video.duration)) video.currentTime = video.duration * seek.valueAsNumber / 1000;
      sync();
    };
    video.addEventListener("play", () => wrap.classList.add("note-active"));
    video.addEventListener("ended", () => {
      if (controls.contains(document.activeElement)) action.focus({preventScroll:true});
      wrap.classList.remove("note-active");
    });
    function sync() {
      const label = video.paused ? playLabel : pauseLabel;
      action.setAttribute("aria-label", label + " · " + video.getAttribute("aria-label"));
      action.classList.toggle("playing", !video.paused);
      seek.disabled = !Number.isFinite(video.duration) || video.duration <= 0;
      if (!seek.disabled) {
        const fraction = video.ended ? 0 : video.currentTime / video.duration;
        duration.textContent = clock(Math.ceil(Math.max(0,video.duration * (1-fraction))));
        seek.value = String(Math.round(1000 * fraction));
        seek.setAttribute("aria-valuetext",clock(Math.floor(video.currentTime)) + " / " + clock(Math.ceil(video.duration)));
        wrap.style.setProperty("--progress", fraction + "turn");
        wrap.style.setProperty("--played", fraction * 100 + "%");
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
    if (next === "preview") {
      previewHint = hint;
      syncConnection();
    }
    if (["error","unsupported","preview"].includes(next)) endHold(sheet);
    close.disabled = next === "sending";
    flip.hidden = next !== "ready";
    cancel.hidden = next !== "recording";
    redo.hidden = replay.hidden = next !== "preview";
    if (next !== "preview") primary.disabled = !["ready","recording","error"].includes(next);
    primary.hidden = ["request","finishing","unsupported"].includes(next);
    primary.textContent = ({
      ready:t("Записати","Record"), recording:t("Зупинити","Stop"), error:retry,
      preview:t("Надіслати","Send"), sending:t("Надсилання…","Sending…")
    })[next] || "";
  }
  let previewHint = "", stopHint = "";
  function syncConnection() {
    if (phase !== "preview") return;
    primary.disabled = !navigator.onLine;
    status.textContent = navigator.onLine ? previewHint :
      t("Без мережі. Не закривайте вікно. Надішліть запис після підключення.",
        "Offline. Keep this window open and send the clip when reconnected.");
  }
  window.addEventListener("offline", syncConnection);
  window.addEventListener("online", syncConnection);
  function release() {
    clearInterval(timer);
    clearTimeout(deadline);
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    lens.srcObject = null;
  }
  let autoSend = false;
  function clear() {
    autoSend = false;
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
        if (token !== generation || media !== stream) return;
        if (phase === "recording") finish(false, t("Запис перервано. Перегляньте відео перед надсиланням.",
          "Recording interrupted. Review before sending."));
        else error(unavailable);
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
  function finish(submit = false, hint = "") {
    if (phase !== "recording") return;
    stopHint = hint;
    autoSend = submit === true;
    endHold(sheet);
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
        if (bytes > limit * .9) finish(false, t("Досягнуто ліміту розміру. Перегляньте запис.", "Size limit reached. Review your clip."));
      };
      rec.onstop = () => {
        if (token !== generation) return;
        release();
        recorder = null;
        if (!bytes || bytes > limit || performance.now()-started < 400) {
          return error(t("Запишіть відео від 1 до 60 секунд, до 10 МБ.", "Record 1–60 seconds, up to 10 MB."));
        }
        const mime = (rec.mimeType || chunks[0].type || mimeType || "").split(";")[0].trim().toLowerCase();
        const type = mime.includes("webm") ? "video/webm" : "video/mp4";
        clip = new File(chunks, type === "video/mp4" ? "note.mp4" : "note.webm", {type});
        receipt = newMessageId();
        lens.classList.remove("mirror");
        lens.muted = false;
        lens.src = url = URL.createObjectURL(clip);
        $(".note-lens").style.setProperty("--progress","0turn");
        state("preview", stopHint || t("Перегляньте перед надсиланням", "Review before sending"));
        syncReplay();
        const submit = autoSend;
        autoSend = false;
        if (submit && sheet.open && !document.hidden) send();
        else replay.focus({preventScroll:true});
      };
      // Keep fragmented MP4 in a single recording. Some mobile encoders
      // produce individual movie headers when asked for timed MP4 chunks.
      if (mimeType?.includes("mp4")) rec.start();
      else rec.start(1000);
      stopHint = "";
      started = performance.now();
      state("recording", t("Запис зі звуком","Recording with sound"));
      timer = setInterval(tick,100);
      deadline = setTimeout(() => finish(false, t("Минуло 60 секунд. Перегляньте запис.", "60 seconds reached. Review your clip.")),60000);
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
    if (!navigator.onLine) return syncConnection();
    lens.pause();
    state("sending");
    const body = new FormData();
    body.append("csrf_token",menu.dataset.csrf);
    body.append("circle","1");
    body.append("client_message_id",receipt);
    body.append("file",clip);
    const controller = new AbortController();
    const abort = () => controller.abort();
    window.addEventListener("offline",abort);
    const timeout = setTimeout(abort, 60000);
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
    } finally {
      window.removeEventListener("offline",abort);
      clearTimeout(timeout);
    }
  }
  // Short taps keep the review workflow. Only an intentional pointer release
  // after capture started can request an automatic upload.
  const mic = document.querySelector(".message-form .chat-audio");
  const voice = document.querySelector(".voice-form");
  const voiceSheet = voice?.closest("dialog");
  const voiceButton = voice?.querySelector("#voice-record");
  const voiceFile = voice?.querySelector("input[type=file]");
  let press = null, swallow = null, sendVoice = false;
  const instruction = t("Утримуйте для запису, відпустіть для надсилання", "Hold to record, release to send");
  const startHint = t("Підготовка… Тримайте кнопку", "Getting ready… Keep holding");
  function hint(session, mode) {
    if (session.mode === mode) return;
    session.mode = mode;
    const label = session.hint;
    label.dataset.mode = mode;
    label.textContent = mode === "cancel" ? t("Відпустіть, щоб скасувати", "Release to cancel") :
      mode === "lock" ? t("Відпустіть для запису без рук", "Release to record hands-free") :
      mode === "waiting" ? startHint : t("Відпустіть, щоб надіслати", "Release to send");
  }
  function live(session) {
    if (press !== session) return;
    session.started = performance.now();
    hint(session, "send");
  }
  function stopTracking(session) {
    clearTimeout(session.timer);
    press = null;
    session.hint?.remove();
    session.guide?.remove();
    session.dialog?.removeAttribute("data-holding");
  }
  // When a limit or device interruption stops capture before release,
  // keep the preview and consume the original gesture's synthetic click.
  function endHold(dialog) {
    if (!press || press.dialog !== dialog) return;
    swallow = press.target;
    stopTracking(press);
  }
  function abortPress() {
    const session = press;
    if (!session) return;
    stopTracking(session);
    if (!session.dialog) return;
    if (session.video) clear();
    else voice.dispatchEvent(new Event("cancelrecording"));
    session.dialog.close();
  }
  async function begin(session) {
    if (press !== session || document.hidden || document.querySelector("dialog[open]")) return;
    const dialog = session.video ? sheet : voiceSheet;
    pauseAll();
    menu.open = false;
    session.dialog = dialog;
    session.hint = document.createElement("strong");
    session.hint.className = "hold-instruction";
    session.hint.setAttribute("role","status");
    session.guide = document.createElement("div");
    session.guide.className = "hold-guide";
    session.guide.textContent = t("← Скасувати     ↑ Зафіксувати", "← Cancel     ↑ Lock");
    hint(session,"waiting");
    dialog.append(session.hint,session.guide);
    dialog.setAttribute("data-holding","");
    if (session.video) opener = shortcut;
    dialog.showModal();
    if (session.video) {
      facing = "user";
      await camera();
      if (press === session && phase === "ready" && dialog.open && !document.hidden) {
        record();
        if (phase === "recording") live(session);
      }
    } else {
      voiceButton.click();
    }
  }
  voiceFile?.addEventListener("recordstart", () => {
    sendVoice = false;
    if (press?.dialog === voiceSheet) live(press);
  });
  voiceFile?.addEventListener("recorderror", () => {
    sendVoice = false;
    endHold(voiceSheet);
  });
  voiceFile?.addEventListener("recordready", () => {
    endHold(voiceSheet);
    const requested = sendVoice;
    sendVoice = false;
    const clipToSend = voiceFile.files[0];
    if (requested && voiceSheet.open && !document.hidden && clipToSend?.size) {
      // Let the recorder finish its own stop callback before reset on submit.
      queueMicrotask(() => {
        if (voiceSheet.open && !document.hidden && voiceFile.files[0] === clipToSend) voice.requestSubmit();
      });
    }
  });
  for (const target of [mic, shortcut]) {
    if (!target || (target === mic && (!voiceSheet || voiceButton.hidden))) continue;
    target.setAttribute("aria-description", instruction);
    target.addEventListener("contextmenu", e => e.preventDefault());
    target.addEventListener("pointerdown", e => {
      if (press || !e.isPrimary || e.button || document.hidden || document.querySelector("dialog[open]")) return;
      try { target.setPointerCapture(e.pointerId); } catch {}
      const session = {target, video:target === shortcut, id:e.pointerId, x:e.clientX, y:e.clientY};
      press = session;
      session.timer = setTimeout(() => begin(session), 200);
    });
  }
  function motion(session, e) {
    const left = session.x - e.clientX, up = session.y - e.clientY;
    if (left >= 64 && left >= up) return "cancel";
    if (up >= 78) return "lock";
    if (left <= -70 || up <= -80) return "cancel";
    return session.started ? "send" : "waiting";
  }
  document.addEventListener("pointerdown", e => {
    swallow = null;
    if (press && press.id !== e.pointerId) abortPress();
  }, true);
  document.addEventListener("pointermove", e => {
    if (press?.id !== e.pointerId) return;
    if (!press.dialog) {
      if (Math.hypot(e.clientX-press.x,e.clientY-press.y)>22) {
        swallow = press.target;
        stopTracking(press);
      }
      return;
    }
    hint(press, motion(press,e));
  },true);
  document.addEventListener("pointerup", e => {
    const session = press;
    if (!session || session.id !== e.pointerId) return;
    if (!session.dialog) { stopTracking(session); return; }
    swallow = session.target;
    const mode = motion(session,e);
    const ready = session.video ? phase === "recording" : voiceButton.hasAttribute("data-recording");
    if (mode === "cancel" || document.hidden || !session.dialog.open) return abortPress();
    if (!ready) {
      // Permission prompt still open: a late device grant must never start capture.
      const waiting = session.video ? phase === "request" : !session.started && !voiceButton.dataset.failed;
      if (waiting) return abortPress();
      stopTracking(session);
      return;
    }
    if (mode === "lock") { stopTracking(session); return; }
    if (!session.started || performance.now() - session.started < 420) {
      abortPress();
      showToast(t("Потримайте кнопку трохи довше", "Hold a little longer"));
      return;
    }
    stopTracking(session);
    if (session.video) finish(true);
    else { sendVoice = true; voiceButton.click(); }
  },true);
  // Mobile browsers synthesize a click after releasing a long press. Never let
  // that click reopen the dialog or hit a send button under the finger.
  document.addEventListener("click", e => {
    if (!swallow || !e.isTrusted || !(e.detail || e.pointerType)) return;
    if (swallow.contains(e.target) || sheet.contains(e.target) || voiceSheet?.contains(e.target)) {
      e.preventDefault();
      e.stopImmediatePropagation();
    }
    swallow = null;
  },true);
  document.addEventListener("pointercancel", e => {
    if (press?.id === e.pointerId) abortPress();
  },true);
  for (const dialog of [sheet,voiceSheet]) dialog?.addEventListener("close", () => {
    if (press?.dialog === dialog) stopTracking(press);
    if (dialog === voiceSheet) sendVoice = false;
  });
  function interrupt() {
    sendVoice = false;
    autoSend = false;
    abortPress();
  }
  window.addEventListener("blur", interrupt);
  window.addEventListener("pagehide", interrupt);
  document.addEventListener("visibilitychange", () => { if (document.hidden) interrupt(); },true);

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
