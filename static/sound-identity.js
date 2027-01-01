/* Device-local, opt-in foreground cues. Calls and gifts keep their own players. */
(() => {
  "use strict";
  window.orysaSound?.dispose();
  const catalog = Object.freeze({
    message: {file:"orysa-message.mp3", interval:1600},
    send: {file:"orysa-send.mp3", interval:450},
    system: {file:"orysa-confirm.mp3", interval:900}
  });
  const key = kind => "orysa-" + kind + "-sound";
  const scope = new AbortController();
  const {signal} = scope;
  let current = null, currentKind = null;
  const last = new Map();
  const enabled = kind => {
    try { return localStorage.getItem(key(kind)) === "1"; } catch { return false; }
  };
  const busy = () => document.hidden || window.orysaRingtone?.active ||
    document.body.classList.contains("call-page") ||
    !!document.querySelector(".incoming-call,.radio-mini[data-state=playing],.radio-mini[data-state=loading],.note-studio[open],.call-panel[open],[data-recording]") ||
    Array.from(document.querySelectorAll("audio,video")).some(media => !media.paused && !media.ended);
  function stop() {
    if (!current) return;
    const audio = current;
    current = null;
    currentKind = null;
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
  }
  function cue(kind, preview = false) {
    if (signal.aborted || !Object.hasOwn(catalog, kind)) return;
    const spec = catalog[kind];
    if ((!preview && !enabled(kind)) || busy() ||
        (!preview && (current || performance.now() - (last.get(kind) ?? -Infinity) < spec.interval))) return;
    if (preview) stop();
    last.set(kind, performance.now());
    const audio = current = new Audio("/static/" + spec.file);
    currentKind = kind;
    audio.preload = "none";
    audio.volume = .65;
    const finish = () => { if (current === audio) stop(); };
    const failed = () => {
      if (current !== audio) return;
      finish();
      if (preview) window.orysaAnnounce?.(document.documentElement.lang === "uk"
        ? "Не вдалося відтворити звук" : "Could not play sound");
    };
    audio.addEventListener("ended", finish, {once:true});
    audio.addEventListener("error", failed, {once:true});
    try { Promise.resolve(audio.play()).catch(failed); } catch { failed(); }
  }
  function sync() {
    for (const kind of Object.keys(catalog)) {
      const input = document.querySelector("[data-orysa-" + kind + "-sound]");
      if (input) input.checked = enabled(kind);
    }
  }
  sync();
  document.addEventListener("change", event => {
    for (const kind of Object.keys(catalog)) {
      if (!event.target.matches("[data-orysa-" + kind + "-sound]")) continue;
      try { localStorage.setItem(key(kind), event.target.checked ? "1" : "0"); } catch {}
      sync();
      if (currentKind === kind && !enabled(kind)) stop();
      break;
    }
  }, {signal});
  document.addEventListener("click", event => {
    const button = event.target.closest("[data-orysa-sound-preview]");
    if (button) cue(button.dataset.orysaSoundPreview, true);
  }, {signal});
  for (const name of ["orysa:ring","orysa:radio-play","orysa:apple-player","recordstart","play"])
    document.addEventListener(name, stop, {capture:true,signal});
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); }, {signal});
  window.addEventListener("storage", event => {
    if (event.key === null || Object.keys(catalog).some(kind => key(kind) === event.key)) {
      sync();
      if (currentKind && !enabled(currentKind)) stop();
    }
  }, {signal});
  window.addEventListener("pagehide", stop, {signal});
  const dispose = () => { stop(); scope.abort(); };
  window.addEventListener("orysa:depart", dispose, {signal,once:true});
  window.orysaSound = Object.freeze({
    message: preview => cue("message", preview),
    sent: preview => cue("send", preview),
    confirm: preview => cue("system", preview),
    stop,dispose
  });
})();
