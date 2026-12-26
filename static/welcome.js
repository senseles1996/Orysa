// The tour runs after app.js resolves invitations. It never publishes a cover.
(() => {
  const stage = document.querySelector(".tour-stage");
  if (!stage) return;
  const panel = stage.closest(".welcome-step");
  const actor = stage.querySelector(".tour-actor");
  const rotate = stage.querySelector(".tour-rotate");
  const play = stage.querySelector(".tour-play");
  const load = stage.querySelector(".tour-load");
  const draft = JSON.parse(stage.dataset.draft);
  draft.model = studioModelId(draft.model);
  const uk = document.documentElement.lang === "uk";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const manual = navigator.connection?.saveData || /(^|-)2g$/.test(navigator.connection?.effectiveType);
  let viewer, loading = false, ready = false, disposed = false;
  let paused = reduce.matches || draft.motion === 2, angle = 0, finger;

  function turn(degrees) {
    angle = Math.round(degrees) % 360;
    if (angle > 180) angle -= 360;
    if (angle < -180) angle += 360;
    rotate.setAttribute("aria-valuenow", angle);
    rotate.setAttribute("aria-valuetext", angle + "°");
    viewer.turn(angle * Math.PI / 180);
  }

  function sync() {
    if (disposed) return;
    const hidden = panel.hidden || document.hidden;
    if (!ready) {
      if (!hidden && !loading && !load.hidden && !manual && !load.dataset.retry) start();
      return;
    }
    viewer.suspend(hidden || paused);
    play.setAttribute("aria-label", paused ? (uk ? "Відтворити" : "Play") : (uk ? "Пауза" : "Pause"));
    play.classList.toggle("paused", paused);
  }

  async function start() {
    if (loading || disposed || ready) return;
    loading = true;
    load.hidden = true;
    actor.setAttribute("aria-busy", "true");
    try {
      const module = await import(versioned("/static/runway-3d.js"));
      if (disposed) return;
      viewer = module.viewer(assetV, {preview:true});
      await viewer.select(actor, draft.model - 1);
      if (disposed) return;
      viewer.portrait(draft);
      viewer.light(draft.light);
      viewer.pose("idle");
      turn(draft.angle);
      ready = true;
      rotate.hidden = play.hidden = !actor.classList.contains("live");
      sync();
    } catch {
      viewer?.dispose();
      viewer = null;
      actor.classList.remove("live");
      load.dataset.retry = "1";
      load.textContent = uk ? "Повторити 3D" : "Retry 3D";
      load.hidden = false;
    } finally {
      loading = false;
      actor.removeAttribute("aria-busy");
    }
  }

  rotate.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    rotate.setPointerCapture(event.pointerId);
    finger = {id:event.pointerId, x:event.clientX, angle, moved:false};
  };
  rotate.onpointermove = event => {
    if (finger?.id !== event.pointerId) return;
    const distance = event.clientX - finger.x;
    if (Math.abs(distance) > 5) finger.moved = true;
    if (finger.moved) turn(finger.angle + distance * .8);
  };
  rotate.onpointerup = event => {
    if (finger?.id === event.pointerId && !finger.moved && !paused) {
      const box = rotate.getBoundingClientRect();
      viewer.react((event.clientX - box.left) / box.width * 2 - 1);
    }
  };
  rotate.onlostpointercapture = () => { finger = null; };
  rotate.onkeydown = event => {
    const angles = {ArrowLeft:angle-15, ArrowRight:angle+15, Home:0, End:180};
    if (Object.hasOwn(angles, event.key)) {
      event.preventDefault();
      turn(angles[event.key]);
    }
  };
  load.onclick = start;
  play.onclick = () => { paused = !paused; sync(); };
  reduce.addEventListener("change", () => { if (reduce.matches) { paused = true; sync(); } });
  const observer = new MutationObserver(sync);
  observer.observe(panel, {attributes:true, attributeFilter:["hidden"]});
  document.addEventListener("visibilitychange", sync);
  window.addEventListener("pagehide", event => {
    if (event.persisted) { viewer?.suspend(true); return; }
    disposed = true;
    observer.disconnect();
    viewer?.dispose();
  });
  window.addEventListener("pageshow", sync);
  load.hidden = false;
  sync();
})();
