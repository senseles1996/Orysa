/* Device-local, opt-in foreground cues. Calls and gifts keep their own players. */
(() => {
  "use strict";
  window.orysaSound?.dispose();
  const key = "orysa-message-sound";
  const scope = new AbortController();
  const {signal} = scope;
  let current = null, last = -Infinity;
  const enabled = () => {
    try { return localStorage.getItem(key) === "1"; } catch { return false; }
  };
  const busy = () => document.hidden || window.orysaRingtone?.active ||
    document.body.classList.contains("call-page") ||
    !!document.querySelector(".incoming-call,.radio-mini[data-state=playing],.radio-mini[data-state=loading],.note-studio[open],.call-panel[open],[data-recording]") ||
    Array.from(document.querySelectorAll("audio,video")).some(media => !media.paused && !media.ended);
  function stop() {
    if (!current) return;
    const audio = current;
    current = null;
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
  }
  function message(preview = false) {
    if ((!preview && !enabled()) || busy() || current ||
        (!preview && performance.now() - last < 1600)) return;
    last = performance.now();
    const audio = current = new Audio("/static/orysa-message.mp3");
    audio.preload = "none";
    audio.volume = .65;
    const finish = () => { if (current === audio) stop(); };
    audio.addEventListener("ended", finish, {once:true});
    audio.addEventListener("error", finish, {once:true});
    audio.play().catch(finish);
  }
  function sync() {
    const input = document.querySelector("[data-orysa-message-sound]");
    if (input) input.checked = enabled();
  }
  sync();
  document.addEventListener("change", event => {
    if (!event.target.matches("[data-orysa-message-sound]")) return;
    try { localStorage.setItem(key, event.target.checked ? "1" : "0"); } catch {}
    sync();
    if (!enabled()) stop();
  }, {signal});
  document.addEventListener("click", event => {
    if (event.target.closest("[data-orysa-sound-preview]")) message(true);
  }, {signal});
  for (const name of ["orysa:ring","orysa:radio-play","orysa:apple-player","recordstart","play"])
    document.addEventListener(name, stop, {capture:true,signal});
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); }, {signal});
  window.addEventListener("storage", event => { if (event.key === key) { sync(); if (!enabled()) stop(); } }, {signal});
  window.addEventListener("pagehide", stop, {signal});
  const dispose = () => { stop(); scope.abort(); };
  window.addEventListener("orysa:depart", dispose, {signal,once:true});
  window.orysaSound = Object.freeze({message,stop,dispose});
})();
