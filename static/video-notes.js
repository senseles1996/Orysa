// Private clips use the same authenticated attachment route as photos.
(() => {
  const chat = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const menu = document.querySelector(".attach-menu");
  if (!chat) return;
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
  const selector = "video.chat-circle-video";
  const galleryMedia = ".gallery-circle video,.chat-gallery video,.chat-gallery audio";
  // Preferences last only for this conversation. Never store private
  // playback history or the identity of a sender on a shared device.
  let circleRate = 1, circlesMuted = false, playbackDenied = false;
  function pauseAll(except) {
    for (const media of chat.querySelectorAll("audio,video.chat-circle-video")) {
      if (media !== except && !media.paused) media.pause();
    }
  }
  document.addEventListener("play", ({target}) => {
    if (!(target instanceof HTMLMediaElement) || target.paused) return;
    if (!chat.contains(target) && !target.matches(galleryMedia)) return;
    if (playbackDenied || document.hidden) return target.pause();
    pauseAll(target);
    for (const media of document.querySelectorAll(galleryMedia)) {
      if (media !== target && !media.paused) media.pause();
    }
  },true);
  // Stop playback when an overlay takes focus, including gallery history
  // navigation. Closing the overlay must never start audio by itself.
  document.addEventListener("focusin", e => {
    if (e.target.closest?.("dialog[open]")) pauseAll();
  });
  window.addEventListener("pagehide", () => pauseAll());
  document.addEventListener("visibilitychange", () => { if (document.hidden) pauseAll(); });
  // Mirror only the currently playing frame. The authenticated media element
  // stays in its original row, with a single decoder and playback position.
  const floating=document.createElement("aside");
  floating.className="note-float";
  floating.hidden=true;
  const jump=button("note-return","");
  jump.setAttribute("aria-label",t("Повернутися до відео","Return to video"));
  const canvas=document.createElement("canvas");
  canvas.width=canvas.height=224;
  const ctx=canvas.getContext("2d");
  const dismiss=button("note-stop","×");
  dismiss.setAttribute("aria-label",t("Зупинити відео","Stop video"));
  jump.append(canvas);
  floating.append(jump,dismiss);
  document.body.append(floating);
  const reducedMotion=matchMedia("(prefers-reduced-motion: reduce)");
  const header=document.querySelector(".conversation-head");
  const composer=document.querySelector(".message-form");
  let active=null,raf=0,last=0,context,level=0;
  const meters=new WeakMap();
  function monitor(video){
    if(reducedMotion.matches || !window.AudioContext)return;
    try{
      context??=new AudioContext();
      if(context.state==="suspended")context.resume().catch(()=>{});
      if(context.state!=="running"||meters.has(video))return;
      const analyser=context.createAnalyser();
      analyser.fftSize=512;
      const source=context.createMediaElementSource(video);
      source.connect(context.destination);
      source.connect(analyser);
      meters.set(video,{source,analyser,samples:new Uint8Array(512)});
    }catch{} // Playback remains available without level metering.
  }
  function releaseFloat(video){
    if(active!==video)return;
    cancelAnimationFrame(raf);
    floating.hidden=true;
    ctx?.clearRect(0,0,224,224);
    video.parentElement?.style.removeProperty("--voice");
    active=null;level=0;
  }
  function draw(now){
    const video=active;
    if(!video)return;
    if(video.paused||video.ended||document.hidden||playbackDenied||!chat.contains(video)||!chat.isConnected){
      video.pause();releaseFloat(video);return;
    }
    raf=requestAnimationFrame(draw);
    if(now-last<40)return;
    last=now;
    const wrap=video.parentElement;
    const rect=video.getBoundingClientRect();
    const top=Math.max(0,header?.getBoundingClientRect().bottom||0);
    const bottom=Math.min(innerHeight,composer?.getBoundingClientRect().top||innerHeight);
    const outside=rect.bottom<=top||rect.top>=bottom;
    if(active!==video)return;
    const meter=meters.get(video);
    let rms=0;
    if(meter&&!reducedMotion.matches&&!video.muted){
      meter.analyser.getByteTimeDomainData(meter.samples);
      for(const v of meter.samples)rms+=((v-128)/128)**2;
      rms=Math.min(1,Math.sqrt(rms/512)*6);
    }
    level+=(rms-level)*(rms>level?.68:.22);
    const surface=outside?floating:wrap;
    surface.style.setProperty("--voice",level.toFixed(2));
    if(video.duration>0)surface.style.setProperty("--progress",video.currentTime/video.duration+"turn");
    if(!outside||!ctx||bottom-top<144){floating.hidden=true;return;}
    if(video.readyState<2){floating.hidden=true;return;}
    floating.style.top=Math.round(top+12)+"px";
    const size=Math.min(video.videoWidth,video.videoHeight);
    if(!size){floating.hidden=true;return;}
    ctx.drawImage(video,(video.videoWidth-size)/2,(video.videoHeight-size)/2,size,size,0,0,224,224);
    floating.hidden=false;
  }
  jump.onclick=()=>active?.scrollIntoView({block:"center",behavior:reducedMotion.matches?"instant":"smooth"});
  dismiss.onclick=()=>active?.pause();
  window.addEventListener("pagehide",event=>{
    if(event.persisted)return;
    if(active)releaseFloat(active);
    context?.close().catch(()=>{});
    context=null;
    floating.remove();
  });
  window.addEventListener("pageshow",()=>{if(chat.isConnected&&!floating.isConnected)document.body.append(floating);});
  const observer = window.IntersectionObserver && new IntersectionObserver(entries => {
    for (const {target, isIntersecting} of entries) {
      if (!target.isConnected || playbackDenied) continue;
      if (isIntersecting && target.preload === "none") target.preload = "metadata";
      // Playback outside the viewport continues in the floating player.
    }
  });
  function denyPlayback() {
    playbackDenied = true;
    observer?.disconnect();
    if(active)releaseFloat(active);
    pauseAll();
    for (const video of chat.querySelectorAll(selector)) {
      video.removeAttribute("src");
      video.load();
      video.parentElement.querySelectorAll("button,input").forEach(el => { el.disabled = true; });
    }
  }
  chat.addEventListener("chatdenied", denyPlayback);
  document.addEventListener("orysa:chat-locked", denyPlayback);

  function enhance(video) {
    if (!video.controls || playbackDenied || !video.isConnected) return;
    const wrap = video.parentElement;
    wrap.classList.add("note-disc");
    video.controls = false;
    video.loop = false;
    video.autoplay = false;
    video.tabIndex = -1;
    video.disablePictureInPicture = true;
    video.disableRemotePlayback = true;
    const action = button("note-playback", "");
    const duration = document.createElement("span");
    duration.className = "note-duration";
    duration.setAttribute("aria-hidden","true");
    const totalMatch = /(\d+):(\d\d)$/.exec(video.getAttribute("aria-label") || "");
    const estimate = totalMatch ? Number(totalMatch[1])*60 + Number(totalMatch[2]) : 0;
    const controls = document.createElement("span");
    controls.className = "note-controls";
    controls.dir = "ltr";
    controls.setAttribute("role","group");
    controls.setAttribute("aria-label",title);
    const sound = button("note-sound", "");
    sound.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3z"/><path class="note-waves" d="M15.5 8a6 6 0 0 1 0 8M18.6 5a10 10 0 0 1 0 14"/><path class="note-silent" d="m16 10 5 5m0-5-5 5"/></svg>';
    const seek = document.createElement("input");
    seek.type = "range";
    seek.min = "0";
    seek.max = "1000";
    seek.value = "0";
    seek.setAttribute("aria-label", t("Позиція відео", "Video position"));
    const rate = button("note-rate", "");
    controls.append(sound,duration,seek,rate);
    wrap.append(action, controls);

    function preferences() {
      rate.textContent = video.playbackRate + "×";
      rate.setAttribute("aria-label",t("Змінити швидкість, зараз ", "Change speed, currently ") + rate.textContent);
      sound.classList.toggle("muted", video.muted);
      sound.setAttribute("aria-label",video.muted ? t("Увімкнути звук","Unmute") : t("Вимкнути звук","Mute"));
    }
    rate.onclick = () => {
      circleRate = [1.25,1.5,2].find(n => n > video.playbackRate) || 1;
      for (const clip of chat.querySelectorAll(selector)) clip.defaultPlaybackRate = clip.playbackRate = circleRate;
    };
    sound.onclick = () => {
      circlesMuted = !video.muted;
      for (const clip of chat.querySelectorAll(selector)) clip.muted = circlesMuted;
    };
    video.muted = circlesMuted;
    if (circleRate !== 1) video.defaultPlaybackRate = video.playbackRate = circleRate;
    video.addEventListener("ratechange", preferences);
    video.addEventListener("volumechange", preferences);
    preferences();

    let pending = 0, failed = false;
    const total = () => Number.isFinite(video.duration) ? video.duration : estimate;
    function sync() {
      const length = total();
      const pos = pending || video.currentTime;
      const fraction = length > 0 ? Math.min(1, pos / length) : 0;
      const label = failed ? t("Повторити","Retry") : video.ended ? t("Переглянути ще раз","Replay") : !video.paused ? pauseLabel :
        pos ? t("Продовжити","Resume") : playLabel;
      const caption = length ? clock(Math.floor(pos)) + " / " + clock(Math.max(1,Math.round(length))) : "–:––";
      action.setAttribute("aria-label", label + " · " + title);
      action.classList.toggle("playing", !failed && !video.paused);
      action.classList.toggle("note-retry", failed);
      const text = failed ? label : "";
      if (action.textContent !== text) action.textContent = text;
      seek.disabled = playbackDenied || !length;
      const shownTime = !pos && video.paused && length ? clock(Math.max(1,Math.round(length))) : caption;
      if (duration.textContent !== shownTime) duration.textContent = shownTime;
      seek.value = String(Math.round(1000 * fraction));
      seek.setAttribute("aria-valuetext", caption);
      wrap.style.setProperty("--progress", fraction + "turn");
      wrap.style.setProperty("--played", fraction * 100 + "%");
    }
    // The duration label lets a user choose a starting point before the
    // browser has loaded metadata. Keep the cursor across a failed request.
    function applySeek() {
      if (pending && Number.isFinite(video.duration)) {
        video.currentTime = Math.min(pending, video.duration);
        pending = 0;
      }
      sync();
    }
    seek.oninput = () => {
      const time = total() * seek.valueAsNumber / 1000;
      if (video.error || !video.readyState || failed) pending = time;
      else video.currentTime = time;
      sync();
    };
    function fail() {
      if (playbackDenied || !video.isConnected) return;
      pending ||= video.currentTime;
      failed = true;
      action.removeAttribute("aria-busy");
      sync();
    }
    video.addEventListener("error",fail);
    if (video.error) fail();
    video.addEventListener("loadedmetadata",applySeek);
    video.addEventListener("waiting", () => {
      if (!video.paused) action.setAttribute("aria-busy","true");
    });
    video.addEventListener("play", () => {
      if(video.paused||playbackDenied)return;
      wrap.classList.add("note-active");
      const reveal = () => {
        if (video.paused || !wrap.isConnected || document.hidden) return;
        const bounds = wrap.getBoundingClientRect();
        const top = (header?.getBoundingClientRect().bottom || 0) + 6;
        const bottom = (composer?.getBoundingClientRect().top || innerHeight) - 24;
        if (bounds.bottom > top && bounds.top < bottom && bounds.bottom > bottom) {
          window.scrollBy({top:Math.min(bounds.bottom-bottom,bounds.top-top),behavior:"instant"});
        }
      };
      requestAnimationFrame(reveal);
      if(active && active!==video) {
        active.parentElement?.classList.remove("note-active");
        releaseFloat(active);
      }
      if(active===video)return;
      active=video;
      raf=requestAnimationFrame(draw);
    });
    video.addEventListener("playing",()=>monitor(video));
    for(const event of ["pause","ended","error","emptied"])video.addEventListener(event,()=>releaseFloat(video));
    video.addEventListener("ended", () => {
      pending = 0;
      action.removeAttribute("aria-busy");
      wrap.classList.remove("note-active");
    });
    for (const event of ["timeupdate","durationchange","play","seeked","ended"]) video.addEventListener(event,sync);
    for (const event of ["playing","pause"]) video.addEventListener(event,() => {
      action.removeAttribute("aria-busy");
      sync();
    });
    action.onclick = () => {
      if (playbackDenied || document.hidden || !video.isConnected) return;
      if (!video.paused && !failed) {
        video.pause();
        wrap.classList.remove("note-active");
        return;
      }
      if (video.ended && !failed) video.currentTime = 0;
      pauseAll(video);
      if (failed || video.error) {
        failed = false;
        video.load();
      }
      action.setAttribute("aria-busy","true");
      monitor(video);
      video.play().catch(err => {
        if (err.name !== "AbortError") fail();
      });
    };
    sync();
    if (observer) observer.observe(video);
    else video.preload = "metadata";
  }
  chat.querySelectorAll(selector).forEach(enhance);
  function visitClips(node, callback) {
    if (node.matches?.(selector)) callback(node);
    else node.querySelectorAll?.(selector).forEach(callback);
  }
  new MutationObserver(records => {
    for (const record of records) {
      for (const node of record.addedNodes) visitClips(node,enhance);
      for (const node of record.removedNodes) visitClips(node,video => {
        if (!video.isConnected) { video.pause(); releaseFloat(video); meters.get(video)?.source.disconnect(); meters.delete(video); observer?.unobserve(video); }
      });
    }
  }).observe(chat,{childList:true,subtree:true});
  if (!menu || !window.HTMLDialogElement) return;

  const editor = document.querySelector(".message-form #reply-box");
  if (editor) {
    const compact = matchMedia("(max-width: 355px)");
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
  // A menu entry is the fallback only if the composer has no camera button.
  if (!composer?.contains(shortcut)) menu.querySelector(".attach-options").prepend(trigger);
  const sheet = document.createElement("dialog");
  sheet.className = "note-studio";
  sheet.setAttribute("aria-label", title);
  sheet.innerHTML = '<header><div><strong></strong><bdi></bdi></div><button type="button" class="note-close">×</button></header>' +
    '<div class="note-lens"><span class="note-silent" hidden></span></div>' +
    '<div class="note-meter"><time></time><label class="note-scrub" hidden><input type="range" min="0" max="1000" value="0"></label>' +
    '<span class="note-slash">/</span><span class="note-total">1:00</span></div>' +
    '<small id="note-hint" role="status"></small><footer></footer>';
  sheet.setAttribute("aria-describedby","note-hint");
  document.body.append(sheet);
  const $ = sel => sheet.querySelector(sel);
  $("strong").textContent = title;
  $("bdi").textContent = document.querySelector(".conversation-head .author-name")?.textContent?.trim() || "";
  const close = $(".note-close");
  close.setAttribute("aria-label", t("Закрити", "Close"));
  const lens = root.querySelector(".circle-preview-video"), status = $("small");
  const meter = $(".note-lens"), silent = $(".note-silent"), scrub = $(".note-scrub"), slider = $("input");
  slider.setAttribute("aria-label",t("Перемотати запис","Seek in recording"));
  lens.disablePictureInPicture = true;
  meter.prepend(lens);
  root.remove();
  const replay = button("note-playback", "");
  meter.append(replay);
  const flip = button("note-flip", ""), mute = button("note-mic",""), pause = button("note-pause","");
  const primary = button("note-primary", "");
  const redo = button("note-redo", "");
  const cancel = button("note-cancel", "");
  const icons = {
    flip:"M20 8a8.7 8.7 0 0 0-15-1L3 10m0-6v6h6m-5 6a8.7 8.7 0 0 0 15 1l2-3m0 6v-6h-6 M10 12a2 2 0 1 1 4 0a2 2 0 1 1-4 0",
    sound:"M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 10v1a7 7 0 0 0 14 0v-1M12 18v4M9 22h6",
    muted:"M9 5a3 3 0 0 1 6 0v5m-6-1v2a3 3 0 0 0 4.5 2.6M5 10v1a7 7 0 0 0 11.5 5.4M19 10v1l-.3 2M12 18v4M9 22h6M3 3l18 18",
    pause:"M8.5 6v12m7-12v12", resume:"M7 4l12 8-12 8Z",
    cancel:"M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
    redo:"M4 10a8 8 0 1 1 1 6M4 4v6h6",
    send:"M21 3L3 10l8 3 3 8zM11 13 21 3"
  };
  function label(node, text, icon, compact=false) {
    node.textContent = compact ? "" : text;
    node.setAttribute("aria-label",text);
    if (compact) node.title = text;
    if (icon) node.insertAdjacentHTML("afterbegin",'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[icon]+'"/></svg>');
  }
  label(flip,t("Змінити камеру","Flip camera"),"flip",true);
  label(cancel,t("Скасувати запис","Cancel recording"),"cancel",true);
  $("footer").append(flip,cancel,redo,primary,pause,mute);
  const unavailable = t("Камера або мікрофон недоступні. Перевірте дозволи браузера.",
    "Camera or microphone unavailable. Check browser permissions.");
  const failed = t("Не вдалося підготувати запис. Спробуйте ще раз.", "Could not prepare recording. Try again.");
  const retry = t("Спробувати знову", "Try again");
  const review = t("Перевірте відео перед надсиланням","Review before sending");
  const limit = 10 * 1024 * 1024, maxMs = 60000;
  let phase, generation = 0, facing, stream, recorder, deadline, timer, started, url, clip, receipt;
  let activeMs = 0, micOff = false, uncertain = false, inFlight, stopChecking;
  let previewHint = "", stopHint = "", autoSend = false;
  function updateMic() {
    for (const track of stream?.getAudioTracks() || []) track.enabled = !micOff;
    label(mute,micOff ? t("Увімкнути мікрофон","Turn microphone on") :
      t("Вимкнути мікрофон","Turn microphone off"),micOff ? "muted" : "sound",true);
    mute.classList.toggle("off",micOff);
    silent.textContent = t("Без звуку","Muted");
    silent.hidden = !micOff || !["ready","recording","paused"].includes(phase);
  }
  mute.onclick = () => { micOff = !micOff; updateMic(); };
  function state(next, hint = "") {
    phase = next;
    sheet.dataset.phase = next;
    status.textContent = hint;
    const capturing = next === "recording" || next === "paused";
    const checking = next === "confirm", reviewing = next === "preview";
    if (["error","unsupported","preview"].includes(next)) endHold(sheet);
    close.disabled = next === "sending";
    flip.hidden = next !== "ready";
    cancel.hidden = !capturing;
    mute.hidden = next !== "ready";
    pause.hidden = !capturing || typeof recorder?.pause !== "function" || typeof recorder?.resume !== "function";
    label(pause, next === "paused" ? t("Продовжити","Resume") : t("Пауза","Pause"),next === "paused" ? "resume" : "pause",true);
    redo.hidden = !reviewing && !checking;
    label(redo,checking ? t("Залишити","Keep") : t("Перезняти","Retake"),checking ? "" : "redo");
    replay.hidden = scrub.hidden = !reviewing;
    $(".note-slash").hidden = reviewing;
    if (!reviewing) $(".note-total").textContent = clip ? clock(Math.max(1,Math.round(activeMs/1000))) : "1:00";
    primary.disabled = !["ready","recording","paused","error","preview","confirm"].includes(next);
    primary.hidden = ["request","finishing","unsupported"].includes(next);
    label(primary,({
      ready:t("Записати","Record"),recording:t("Готово","Done"),paused:t("Готово","Done"),
      error:retry,confirm:t("Перезняти","Retake"),preview:t("Надіслати","Send"),sending:t("Надсилання…","Sending…")
    })[next] || "");
    if (reviewing) {
      previewHint = hint;
      syncReplay();
      syncConnection();
    }
    updateMic();
  }
  function syncConnection() {
    if (phase !== "preview") return;
    primary.disabled = !navigator.onLine;
    label(primary,uncertain ? t("Повторити","Retry") : t("Надіслати","Send"),"send");
    status.textContent = !navigator.onLine ?
      t("Без мережі. Залиште перегляд відкритим, щоб надіслати пізніше.",
        "Offline. Leave this preview open to send when reconnected.") :
      uncertain ? t("Надсилання не підтверджено. Можна повторити без дублювання.",
        "Delivery unconfirmed. You can retry without sending a duplicate.") : previewHint;
  }
  window.addEventListener("offline", syncConnection);
  window.addEventListener("online", syncConnection);
  function stopClock() {
    clearInterval(timer);
    clearTimeout(deadline);
  }
  function release() {
    stopClock();
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    lens.srcObject = null;
  }
  function clear() {
    autoSend = uncertain = false;
    generation++;
    stopChecking?.();
    stopChecking = null;
    inFlight?.abort();
    inFlight = null;
    if (recorder && recorder.state !== "inactive") {
      try { recorder.stop(); } catch {}
    }
    recorder = null;
    release();
    lens.pause();
    lens.removeAttribute("src");
    lens.load();
    if (url) URL.revokeObjectURL(url);
    clip = url = receipt = null;
    activeMs = 0;
    started = null;
    lens.classList.remove("mirror");
    meter.style.setProperty("--progress","0turn");
    $("time").textContent = "0:00";
    sheet.classList.remove("note-last");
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
        video:{facingMode:{ideal:facing},width:{ideal:640},height:{ideal:640},frameRate:{ideal:24,max:30}},
        audio:{echoCancellation:true,noiseSuppression:true}
      });
      if (token !== generation || !sheet.open || document.hidden) {
        media.getTracks().forEach(track => track.stop());
        return;
      }
      stream = media;
      const direction = media.getVideoTracks()[0].getSettings().facingMode || facing;
      lens.classList.toggle("mirror",direction === "user");
      lens.muted = true;
      lens.srcObject = stream;
      for (const track of media.getTracks()) track.onended = () => {
        if (token !== generation || media !== stream) return;
        if (phase === "recording" || phase === "paused") finish(false, t("Запис перервано. Перевірте відео.","Recording interrupted. Review your clip."));
        else error(unavailable);
      };
      await lens.play();
      if (token === generation && sheet.open) state("ready",t("До 60 секунд. Камера готова","Up to 60 seconds. Camera ready"));
    } catch (err) {
      if (token === generation) error(err.name === "NotReadableError" ?
        t("Камера зайнята. Завершіть інший запис або дзвінок.","Camera busy. End the other recording or call.") : unavailable);
    }
  }
  function elapsed() {
    return Math.min(maxMs,activeMs + (started === null ? 0 : performance.now()-started));
  }
  function tick() {
    const ms = elapsed();
    $("time").textContent = clock(Math.floor(ms/1000));
    meter.style.setProperty("--progress",ms/maxMs+"turn");
    sheet.classList.toggle("note-last",ms>=50000);
  }
  function runClock() {
    started = performance.now();
    state("recording",micOff ? t("Запис без звуку","Recording without sound") : t("Запис зі звуком","Recording with sound"));
    timer = setInterval(tick,100);
    deadline = setTimeout(() => finish(false,t("Минуло 60 секунд. Перевірте запис.","60 seconds reached. Review your clip.")),maxMs-activeMs);
  }
  function freeze() {
    activeMs = elapsed();
    started = null;
    stopClock();
    tick();
  }
  pause.onclick = () => {
    if (!recorder) return;
    try {
      if (phase === "recording") {
        recorder.pause();
        freeze();
        state("paused",t("Пауза. Можна продовжити або завершити","Paused. Resume or finish the clip"));
      } else if (phase === "paused") {
        recorder.resume();
        runClock();
      }
    } catch { finish(false,t("Запис перервано. Перевірте відео.","Recording interrupted. Review your clip.")); }
  };
  function finish(submit = false, hint = "") {
    if (phase !== "recording" && phase !== "paused") return;
    freeze();
    stopHint = hint;
    autoSend = submit === true;
    endHold(sheet);
    state("finishing",t("Готуємо перегляд…","Preparing preview…"));
    try { if (recorder.state !== "inactive") recorder.stop(); }
    catch { error(failed); }
    release();
  }
  function record() {
    if (phase !== "ready" || !stream || !sheet.open || document.hidden) return;
    const token = generation;
    const chunks = [];
    let bytes = 0;
    try {
      const mimeType = ["video/mp4","video/webm;codecs=vp8,opus","video/webm"]
        .find(type => MediaRecorder.isTypeSupported?.(type));
      const options = {videoBitsPerSecond:800000,audioBitsPerSecond:64000};
      if (mimeType) options.mimeType = mimeType;
      const rec = recorder = new MediaRecorder(stream,options);
      rec.onerror = () => { if (token === generation) error(failed); };
      rec.ondataavailable = ({data}) => {
        if (token !== generation || !data.size) return;
        bytes += data.size;
        if (bytes <= limit) chunks.push(data);
        if (bytes > limit * .9) finish(false,t("Досягнуто ліміту розміру. Перевірте запис.","Size limit reached. Review your clip."));
      };
      rec.onstop = () => {
        if (token !== generation || !sheet.open) return;
        if (started !== null) freeze();
        release();
        recorder = null;
        if (!bytes || bytes > limit || activeMs < 1000) {
          return error(t("Запишіть відео від 1 до 60 секунд, до 10 МБ.", "Record 1–60 seconds, up to 10 MB."));
        }
        const mime = (rec.mimeType || chunks[0].type || mimeType || "").split(";")[0].trim().toLowerCase();
        const type = mime.includes("webm") ? "video/webm" : "video/mp4";
        clip = new File(chunks, type === "video/mp4" ? "note.mp4" : "note.webm", {type});
        receipt = newMessageId();
        lens.classList.remove("mirror");
        lens.muted = false;
        lens.src = url = URL.createObjectURL(clip);
        meter.style.setProperty("--progress","0turn");
        sheet.classList.remove("note-last");
        state("preview", stopHint || (micOff ? t("Запис без звуку. Перевірте відео","Silent clip. Review before sending") : review));
        const submit = autoSend;
        autoSend = false;
        if (submit && sheet.open && !document.hidden) send();
        else replay.focus({preventScroll:true});
      };
      // Keep fragmented MP4 in a single recording on mobile encoders.
      if (mimeType?.includes("mp4")) rec.start();
      else rec.start(1000);
      stopHint = "";
      runClock();
    } catch { error(failed); }
  }
  function previewSeconds() {
    // Some locally recorded WebM files report Infinity before the first seek.
    return Number.isFinite(lens.duration) && lens.duration > 0 ? lens.duration : activeMs/1000;
  }
  function syncReplay() {
    if (!clip || phase !== "preview") return;
    replay.classList.toggle("playing", !lens.paused);
    replay.setAttribute("aria-label", lens.paused ? playLabel : pauseLabel);
    const duration = previewSeconds(), position = Math.min(lens.currentTime || 0, duration);
    const progress = duration > 0 ? position / duration : 0;
    const current = clock(Math.floor(position)), total = clock(Math.max(1,Math.round(duration)));
    $("time").textContent = current;
    $(".note-total").textContent = total;
    slider.value = String(Math.round(progress*1000));
    slider.setAttribute("aria-valuetext",current+" / "+total);
    slider.disabled = !lens.readyState || duration <= 0;
    meter.style.setProperty("--progress",progress+"turn");
    scrub.style.setProperty("--played",progress*100+"%");
  }
  for (const event of ["play","pause","timeupdate","durationchange","loadedmetadata","ended","seeked"]) {
    lens.addEventListener(event,syncReplay);
  }
  slider.oninput = () => {
    if (phase !== "preview" || !clip) return;
    try { lens.currentTime = previewSeconds()*slider.valueAsNumber/1000; }
    catch { status.textContent = t("Перемотування недоступне","Seeking unavailable"); }
    syncReplay();
  };
  replay.onclick = () => {
    if (phase !== "preview") return;
    if (!lens.paused) return lens.pause();
    pauseAll();
    lens.play().catch(err => {
      if (phase === "preview" && err.name !== "AbortError") status.textContent = t("Не вдалося відтворити запис","Could not play recording");
    });
  };
  function delivered(id) {
    chatPulse();
    sheet.close();
    chat.dispatchEvent(new CustomEvent("chatattachment",{detail:id}));
  }
  async function send() {
    if (phase !== "preview" || !clip || !sheet.open || document.hidden) return;
    const token = generation;
    if (!navigator.onLine) return syncConnection();
    stopChecking?.();
    stopChecking = null;
    lens.pause();
    state("sending", t("Готуємо відео для доставки…","Preparing your clip for delivery."));
    const body = new FormData();
    body.append("csrf_token",menu.dataset.csrf);
    body.append("circle","1");
    if(circleReply)body.append("reply_to",circleReply);
    body.append("client_message_id",receipt);
    body.append("file",clip);
    const controller = inFlight = new AbortController();
    const abort = () => controller.abort();
    window.addEventListener("offline",abort);
    const timeout = setTimeout(abort,60000);
    try {
      const response = await fetch(menu.dataset.action, {
        method:"POST",body,credentials:"same-origin",redirect:"error",headers:{Accept:"application/json"},signal:controller.signal
      });
      const result = await response.json();
      if (token !== generation || !sheet.open) return;
      if (response.status === 423 && result?.locked) return lockConversation();
      if (response.status === 401 || response.status === 403) {
        discard();
        showToast(t("Доступ змінився. Відкрийте чат знову.","Access changed. Reopen this chat."),"error");
        return;
      }
      if (response.ok && result?.ok && Number.isSafeInteger(result.id) && result.id > 0) return delivered(result.id);
      if (isWriteRefusal(response,result) || (response.status === 507 && result?.error)) {
        uncertain = false;
        return state("preview",result.error);
      }
      throw Error("unconfirmed");
    } catch {
      if (token !== generation || !sheet.open) return;
      uncertain = true;
      state("preview",review);
      // A dropped response is not a failed send. Ask about this exact
      // receipt and only repeat the upload on the sender's explicit tap.
      const path = menu.dataset.action.replace(/\/attach$/, "");
      stopChecking = watchChatReceipt(path,"circle",receipt,status,result => {
        if (token !== generation || !sheet.open || !uncertain) return;
        if (result.state === "sent") delivered(result.id);
        else sheet.close();
        showChatReceipt(chat,result.state);
      });
    } finally {
      window.removeEventListener("offline",abort);
      clearTimeout(timeout);
      if (inFlight === controller) inFlight = null;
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
    // Do not invite a release until it would produce a usable clip.
    if (session.video && mode === "send" && performance.now()-session.started < 1000) mode = "short";
    if (session.mode === mode) return;
    session.mode = mode;
    const label = session.hint;
    label.dataset.mode = mode;
    label.textContent = mode === "cancel" ? t("Відпустіть, щоб скасувати", "Release to cancel") :
      mode === "lock" ? t("Відпустіть для фіксації", "Release to record hands-free") :
      mode === "short" ? t("Потримайте ще мить", "Keep holding a moment") :
      mode === "waiting" ? startHint : t("Відпустіть, щоб надіслати", "Release to send");
  }
  function live(session) {
    if (press !== session) return;
    session.started = performance.now();
    if (!["lock","cancel"].includes(session.mode)) hint(session, "send");
    if (session.video) session.minimum = setTimeout(() => {
      if (session === press && session.mode === "short") hint(session, "send");
    },1010);
  }
  function stopTracking(session) {
    clearTimeout(session.timer);
    clearTimeout(session.minimum);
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
    swallow = session.target;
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
      micOff = false;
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
      if (target.disabled || press || !e.isPrimary || e.button || document.hidden || document.querySelector("dialog[open]")) return;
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
    if (mode === "lock") { stopTracking(session); chatPulse(); return; }
    if (!session.started || performance.now() - session.started < (session.video ? 1000 : 420)) {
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

  let opener;
  function discard() {
    if (press?.dialog === sheet) endHold(sheet);
    clear();
    if (sheet.open) sheet.close();
  }
  let circleReply="";
  chat.addEventListener("circle-reply",event=>{
    const row=event.target.closest(".bubble-row");
    if(!row||!row.querySelector(selector)||sheet.open||document.hidden||playbackDenied||
       !/^msg-[1-9]\d*$/.test(row.id)||document.querySelector("dialog[open]"))return;
    circleReply=row.id.slice(4);
    $("strong").textContent=t("Відеовідповідь","Video reply");
    shortcut.click();
  });
  trigger.onclick = shortcut.onclick = event => {
    opener = event.currentTarget === shortcut ? shortcut : menu.querySelector("summary");
    menu.open = false;
    if (sheet.open) return;
    pauseAll();
    facing = "user";
    micOff = false;
    sheet.showModal();
    camera();
  };
  flip.onclick = () => {
    if (phase !== "ready") return;
    facing = facing === "user" ? "environment" : "user";
    camera();
  };
  redo.onclick = () => {
    if (phase === "confirm") return state("preview",previewHint);
    if (phase !== "preview") return;
    lens.pause();
    state("confirm",t("Перезняти відео? Цей запис буде втрачено.","Retake video? This clip will be lost."));
    redo.focus({preventScroll:true});
  };
  primary.onclick = () => {
    if (phase === "ready") record();
    else if (phase === "recording" || phase === "paused") finish();
    else if (phase === "error" || phase === "confirm") camera();
    else if (phase === "preview") send();
  };
  cancel.onclick = close.onclick = () => { if (phase !== "sending") discard(); };
  sheet.oncancel = e => {
    e.preventDefault();
    if (phase === "confirm") state("preview",previewHint);
    else if (phase !== "sending") discard();
  };
  sheet.onclose = () => {
    if (sheet.open) return;
    circleReply="";
    $("strong").textContent=title;
    clear();
    opener?.focus({preventScroll:true});
  };
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) return;
    pauseAll();
    if (!sheet.open) return;
    if (phase === "recording" || phase === "paused") finish(false,t("Запис зупинено. Перевірте відео.","Recording stopped. Review your clip."));
    else if (phase === "request" || phase === "ready") discard();
    else lens.pause();
  });
  // The hidden folder may lock in another tab while the camera permission
  // prompt, a paused recorder, a local preview or a receipt check is open.
  function seal() {
    autoSend = false;
    if (press && !press.video) abortPress();
    if (sheet.open) discard();
  }
  chat.addEventListener("chatdenied",seal);
  document.addEventListener("orysa:chat-locked",seal);
  window.addEventListener("pagehide",seal);
  if (document.querySelector('meta[name="orysa-chat-until"]')) {
    new MutationObserver(() => {
      if (document.documentElement.classList.contains("chats-obscured")) seal();
    }).observe(document.documentElement,{attributes:true,attributeFilter:["class"]});
  }
})();
