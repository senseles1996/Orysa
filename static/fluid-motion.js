/* Device-local Orysa Fluid timing. The blocking boot script already set the
   attribute before the first paint; this keeps the settings row in sync. */
(() => {
  const modes = ["system", "calm", "fluid", "lively", "off"];
  const root = document.documentElement;
  function reduce() {
    return matchMedia("(prefers-reduced-motion: reduce)").matches;
  }
  window.orysaFluidStill = () => {
    const mode = root.dataset.fluid;
    if (mode === "off") return true;
    if (mode === "calm" || mode === "fluid" || mode === "lively") return false;
    return reduce();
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
  });
  window.addEventListener("storage", event => {
    if (event.key === "orysa-fluid") apply(event.newValue || "system", false);
  });
})();
