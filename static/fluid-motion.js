/* Device-local Orysa Fluid timing. The blocking boot script already set the
   attribute before the first paint; this keeps the settings row in sync. */
(() => {
  window.orysaFluidDispose?.();
  const scope = new AbortController();
  const {signal} = scope;
  window.orysaFluidDispose = () => scope.abort();
  window.addEventListener("orysa:depart", window.orysaFluidDispose, {once:true,signal});
  const modes = ["system", "calm", "fluid", "lively", "off"];
  const root = document.documentElement;
  function reduce() {
    return matchMedia("(prefers-reduced-motion: reduce)").matches;
  }
  window.orysaFluidStill = () => {
    const mode = root.dataset.fluid;
    return mode === "off" || reduce();
  };
  function apply(mode, persist) {
    const next = modes.includes(mode) ? mode : "system";
    if (next === "system") root.removeAttribute("data-fluid");
    else root.dataset.fluid = next;
    if (persist) {
      try { localStorage.setItem("orysa-fluid", next); } catch (e) {}
    }
    const box = document.getElementById("motion");
    if (!box) return;
    const input = box.querySelector(`input[name="orysa-fluid"][value="${next}"]`);
    if (input) input.checked = true;
    const summary = box.querySelector("summary");
    const picked = input?.parentElement?.querySelector("span");
    if (summary && picked) {
      let note = summary.querySelector(".setting-note");
      if (!note) {
        note = document.createElement("span");
        note.className = "setting-note";
        summary.append(note);
      }
      note.textContent = picked.textContent;
    }
    const dot = box.querySelector(".fluid-preview i");
    if (dot) {
      dot.style.animation = "none";
      void dot.offsetWidth;
      dot.style.animation = "";
    }
  }
  let stored = "system";
  try { stored = localStorage.getItem("orysa-fluid") || "system"; } catch (e) {}
  apply(stored, false);
  document.getElementById("motion")?.addEventListener("change", event => {
    const input = event.target;
    if (input?.name === "orysa-fluid") apply(input.value, true);
  }, {signal});
  window.addEventListener("storage", event => {
    if (event.key === "orysa-fluid" || event.key === null) apply(event.newValue || "system", false);
  }, {signal});
})();

// One transient cue per visual element. Never delay route, focus or network work.
(() => {
  window.orysaMotion?.dispose?.();
  const cues = new WeakMap();
  const running = new Set();
  const cancelAll = () => { for (const animation of running) animation.cancel(); running.clear(); };
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  window.orysaCueTime = ms => {
    if (reduce.matches || window.orysaFluidStill()) return 0;
    const mode = document.documentElement.dataset.fluid;
    return Math.round(ms * (mode === 'calm' ? 1.45 : mode === 'lively' ? .68 : 1));
  };
  window.orysaCue = (el, frames, ms, delay = 0) => {
    if (!el?.animate) return;
    cues.get(el)?.cancel();
    const duration = window.orysaCueTime(ms);
    if (!duration || document.hidden || !el.isConnected) return;
    const animation = el.animate(frames, {duration, delay:window.orysaCueTime(delay),
      easing:'cubic-bezier(.21,.77,.23,1)', fill:'backwards'});
    cues.set(el, animation);
    running.add(animation);
    const clear = () => { running.delete(animation); if (cues.get(el) === animation) cues.delete(el); };
    animation.finished.then(clear, clear);
    return animation;
  };
  window.orysaMotion = Object.freeze({
    duration: Object.freeze({press:150, panel:260, tab:240, reaction:180, celebration:310, caption:245, garment:205, emblem:285, reveal:245, roomLabel:220, flight:320}),
    dispose() { cancelAll(); scope.abort(); },
    cue(el, frames, kind, delay=0) {
      const ms = this.duration[kind];
      if (Number.isFinite(ms)) return window.orysaCue(el, frames, ms, delay);
    },
  });
  const scope = new AbortController();
  const {signal} = scope;
  window.addEventListener("pagehide", cancelAll, {signal});
  reduce.addEventListener?.("change", () => { if (reduce.matches) cancelAll(); }, {signal});
  document.addEventListener("visibilitychange", () => { if (document.hidden) cancelAll(); }, {signal});
  document.getElementById("motion")?.addEventListener("change", () => {
    if (window.orysaFluidStill()) cancelAll();
  }, {signal});
  window.addEventListener("storage", event => {
    if ((event.key === "orysa-fluid" || event.key === null) && window.orysaFluidStill()) cancelAll();
  }, {signal});
  window.addEventListener("orysa:depart", () => { cancelAll(); scope.abort(); }, {once:true,signal});
  // A single device-local haptic gate; supported browsers only, never in the background.
  let lastHaptic = -Infinity;
  const pulses = Object.freeze({message:9, reaction:12, hold:10, strike:9, goal:20});
  window.orysaHaptic = kind => {
    if (!Object.hasOwn(pulses, kind) || document.hidden || window.orysaFluidStill() ||
        !navigator.vibrate || performance.now() - lastHaptic < 80) return false;
    try {
      lastHaptic = performance.now();
      return navigator.vibrate(pulses[kind]);
    } catch { return false; }
  };
})();
