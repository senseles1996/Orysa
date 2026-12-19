// Keep voice and video off the 3D render path, including the initial ICE handshake.
window.orysaCallStage = function (card) {
  const portrait = card.querySelector(".call-portrait");
  if (!portrait) return null;
  const bust = portrait.querySelector(".call-bust");
  const timer = card.querySelector(".call-duration");
  const note = card.querySelector(".call-fallback");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const photo = portrait.querySelector(".call-photo");
  if (photo) {
    const show = () => { if (photo.naturalWidth) portrait.classList.add("has-photo"); };
    photo.addEventListener("load", show, {once:true});
    show();
  }
  let generation = 0, clock = null, actor = null, suspended = false;
  function release() {
    const old = actor;
    actor = null;
    bust.classList.remove("live");
    bust.replaceChildren();
    try {
      old?.dispose?.();
      old?.stop?.();
    } catch { /* A lost graphics context must not interrupt call cleanup. */ }
  }

  async function animate(token) {
    try {
      const cover = JSON.parse(portrait.dataset.cover);
      if (cover) {
        const version = card.dataset.version;
        const {viewer} = await import("/static/runway-3d.js?v=" + encodeURIComponent(version));
        if (token !== generation) return;
        const model = actor = viewer(version,{preview:true,wide:true,call:true});
        await model.select(bust,cover.model-1);
        if (token !== generation) return;
        model.suspend(suspended);
        model.light(cover.light);
        model.portrait(cover);
        model.frame(2);
      } else {
        // Use the person's editable legacy avatar when no active studio cover exists.
        await loadAvatarChunks();
        if (token !== generation) return;
        const canvas = document.createElement("canvas");
        canvas.className = "call-classic";
        bust.append(canvas);
        const cfg = JSON.parse(portrait.dataset.config);
        const model = await window.OrysaAvatar3D.mountAvatar3D(canvas,{...cfg,framing:"face",call:true});
        if (token !== generation) { model.stop(); return; }
        actor = model;
        window.OrysaApplyFaceShape?.(model,cfg);
        bust.classList.add("live");
      }
    } catch {
      if (token !== generation) return;
      release();
      note.textContent = document.documentElement.lang === "uk"
        ? "3D недоступне. Голосовий зв’язок працює."
        : "3D unavailable. Audio is still connected.";
      note.hidden = false;
    }
  }
  return {
    connected(mode) {
      suspended = false;
      actor?.suspend?.(false);
      if (clock !== null) return;
      const start = performance.now();
      const tick = () => {
        const seconds = Math.floor((performance.now()-start)/1000);
        const pad = n => String(n).padStart(2,"0");
        const hours = Math.floor(seconds/3600);
        timer.textContent = (hours ? hours + ":" : "") + pad(Math.floor(seconds/60)%60) + ":" + pad(seconds%60);
      };
      tick();
      timer.hidden = false;
      clock = setInterval(tick,1000);
      if (mode === "avatar") animate(++generation);
    },
    level(value) {
      if (clock === null || suspended || reduced.matches || document.hidden) return;
      portrait.style.setProperty("--voice", value.toFixed(2));
      actor?.speak?.(value);
    },
    suspend() {
      suspended = true;
      actor?.suspend?.(true);
      portrait.style.removeProperty("--voice");
    },
    end() {
      ++generation;
      clearInterval(clock);
      clock = null;
      timer.hidden = note.hidden = true;
      portrait.style.removeProperty("--voice");
      release();
    }
  };
};
