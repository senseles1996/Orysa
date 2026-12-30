// Aura is an owner-only preview. The room uses two renders of the original
// meshes. Allocate an interactive 3D view only while the inspector is open.
export function interior(root, hero, url, t) {
  // A lazy import can finish after the portable radio router has left the profile.
  if (!root.isConnected || !hero.isConnected) return;
  const stage = root.querySelector('.world-room');
  const key = 'orysa:aura:v1:' + location.pathname;
  const read = (name, fallback) => {
    try { return localStorage.getItem(key + name) ?? fallback; }
    catch { return fallback; }
  };
  const save = (name, value) => {
    try { localStorage.setItem(key + name, value); } catch {}
  };
  let place = stage.dataset.scene;
  let active = new URLSearchParams(location.search).get('room') === 'aura' ||
    (Boolean(place) && read(':scene', '') === place);
  let lit = read(':light', '1') === '1';
  const title = t('Крісло й торшер', 'Armchair and floor lamp');
  const lamp = t('Торшер', 'Floor lamp');
  const control = (name, text) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'aura-' + name;
    button.textContent = text;
    return button;
  };
  const switcher = control('choice', 'Aura');
  switcher.setAttribute('aria-label', t('Інтер’єр Aura','Aura interior'));
  hero.append(switcher);
  const art = document.createElement('div');
  art.className = 'aura-art';
  art.setAttribute('aria-hidden','true');
  art.innerHTML = '<div class="aura-furniture"><img alt="" draggable="false"></div>';
  const pins = document.createElement('div');
  pins.className = 'aura-pins';
  const power = control('power','');
  power.setAttribute('aria-label',lamp);
  const inspect = control('inspect','3D');
  inspect.setAttribute('aria-label',t('Оглянути меблі в 3D','View furniture in 3D'));
  inspect.setAttribute('aria-haspopup','dialog');
  pins.append(power, inspect);
  hero.append(pins);
  const dialog = document.createElement('dialog');
  dialog.className = 'aura-detail';
  dialog.setAttribute('aria-label', title);
  dialog.innerHTML = '<header><h2></h2></header>' +
    '<div class="aura-orbit"><img alt="" draggable="false"></div>' +
    '<p role="status"></p><div class="aura-controls"></div>';
  document.body.append(dialog);
  const close = control('close','×');
  close.setAttribute('aria-label',t('Закрити','Close'));
  dialog.querySelector('header').append(close);
  dialog.querySelector('h2').textContent = title;
  const orbit = dialog.querySelector('.aura-orbit');
  const status = dialog.querySelector('[role=status]');
  const controls = dialog.querySelector('.aura-controls');
  const left = control('rotate','↶'), right = control('rotate','↷');
  left.setAttribute('aria-label',t('Повернути вліво','Rotate left'));
  right.setAttribute('aria-label',t('Повернути вправо','Rotate right'));
  const toggle = control('lamp',lamp);
  controls.append(left,toggle,right);
  const link = document.createElement('a');
  const quick = link.relList?.supports?.('ar');
  if (quick) {
    link.rel = 'ar';
    link.href = url('/static/orysa-aura.usdz');
    const thumbnail = document.createElement('img');
    thumbnail.alt = '';
    thumbnail.loading = 'lazy';
    link.append(thumbnail,t('Приміряти в кімнаті · AR','View in your room · AR'));
  } else {
    link.href = url('/static/models/orysa-aura.glb');
    link.download = 'Orysa-Aura.glb';
    link.textContent = t('Завантажити 3D-модель · GLB','Download 3D model · GLB');
  }
  dialog.append(link);
  let display, task, origin, yaw = 0, retired = false;
  // A dialog is a local navigation step. Keep the room's URL, router
  // state and camera intact, and never traverse an entry we did not create.
  const savedStep = history.state?.orysaAuraInspector;
  const inspectorStep = savedStep?.url === location.href && typeof savedStep.id === 'string'
    ? savedStep.id : performance.timeOrigin + ':' + performance.now();
  const ownsStep = () => history.state?.orysaAuraInspector?.id === inspectorStep &&
    history.state.orysaAuraInspector.url === location.href;
  let returning = false;
  function clearStep() {
    if (!history.state?.orysaAuraInspector) return;
    const {orysaAuraInspector, ...state} = history.state;
    try { history.replaceState(state, '', location.href); } catch {}
  }
  // A reload of an inspector entry can restore it; a different room or
  // profile must never consume that entry.
  if (history.state?.orysaAuraInspector && !ownsStep()) clearStep();
  const pictures = {
    on: url('/static/aura-on.webp'), off: url('/static/aura-off.webp')
  };
  let prefetched;
  function light() {
    for (const button of [power,toggle]) button.setAttribute('aria-pressed',String(lit));
    const src = pictures[lit ? 'on' : 'off'];
    for (const img of [art.querySelector('img'), orbit.querySelector('img')]) {
      if (img.getAttribute('src') !== src) img.src = src;
    }
    // The second lighting state is fetched only after Aura is shown. It is
    // cached before the first tap in the room or the still-image fallback.
    if (!prefetched) {
      prefetched = new Image();
      prefetched.src = pictures[lit ? 'off' : 'on'];
    }
    art.classList.toggle('aura-lit',lit);
    dialog.classList.toggle('aura-lit',lit);
    display?.draw(yaw,lit,{animateLight:true});
  }
  function switchLight() {
    lit = !lit;
    save(':light',lit ? '1' : '0');
    light();
  }
  // A touch immediately after an orbit gesture may not produce a click.
  // Commit on release inside the control, ignoring its follow-up mouse event.
  for (const button of [power,toggle]) {
    button.style.touchAction = 'manipulation';
    let press, released = -Infinity;
    button.onpointerdown = e => {
      if (!e.isPrimary) return;
      released = -Infinity;
      press = e.pointerType === 'touch' ? e : null;
    };
    button.onpointercancel = () => { press = null; };
    button.onpointerup = e => {
      if (press?.pointerId !== e.pointerId) return;
      const start = press;
      press = null;
      released = performance.now();
      if (Math.hypot(e.clientX-start.clientX,e.clientY-start.clientY) <= 12 &&
          button.contains(document.elementFromPoint(e.clientX,e.clientY))) switchLight();
    };
    button.onclick = e => {
      if (e.detail && performance.now()-released < 800) return;
      switchLight();
    };
  }
  const turn = (delta, animateAngle = true) => {
    // Keep the unwrapped target: a turn crossing 360° must follow the short arc.
    yaw += delta;
    display?.draw(yaw,lit,{animateAngle});
  };
  left.onclick = () => turn(-Math.PI/6);
  right.onclick = () => turn(Math.PI/6);
  orbit.onpointerdown = e => {
    if (!display || !e.isPrimary || e.button !== 0) return;
    orbit.setPointerCapture(e.pointerId);
    // Interrupt a button turn from its current visual position, not its target.
    yaw = display.angle();
    display.draw(yaw,lit);
    origin = e.clientX;
    orbit.classList.add('aura-dragging');
  };
  orbit.onpointermove = e => {
    if (origin == null || !orbit.hasPointerCapture(e.pointerId) || !orbit.clientWidth) return;
    turn((e.clientX - origin)*5/orbit.clientWidth, false);
    origin = e.clientX;
  };
  orbit.onlostpointercapture = () => {
    origin = null;
    orbit.classList.remove('aura-dragging');
  };
  dialog.onkeydown = e => {
    if (display && ['ArrowLeft','ArrowRight'].includes(e.key)) {
      e.preventDefault();
      turn((e.key === 'ArrowLeft' ? -1 : 1)*Math.PI/12);
    }
  };
  function dispose() {
    task?.abort();
    task = null;
    display?.dispose();
    display = null;
    yaw = 0;
    origin = null;
    orbit.classList.remove('aura-live','aura-dragging');
    left.disabled = right.disabled = true;
  }
  function fallback() {
    dispose();
    status.textContent = t('Показано зображення. 3D-модель нижче.',
                           'Showing a still. 3D model below.');
  }
  function closeInspector(traverse = false, restore = true) {
    dispose();
    if (dialog.open) dialog.close();
    if (restore && inspect.getClientRects().length) {
      inspect.focus({preventScroll:true});
      // Chromium can clear focus again after same-document history traversal.
      // Do not steal focus if the user has already reached another control.
      requestAnimationFrame(() => {
        if (!retired && !dialog.open && !document.querySelector('dialog[open]') &&
            document.activeElement === document.body && inspect.getClientRects().length)
          inspect.focus({preventScroll:true});
      });
    }
    if (traverse && ownsStep() && !returning) {
      returning = true;
      history.back();
    }
  }
  close.onclick = () => closeInspector(true);
  dialog.addEventListener('cancel', event => {
    event.preventDefault();
    closeInspector(true);
  });
  dialog.addEventListener('close', () => {
    if (!dialog.open) dispose();
  });
  async function openInspector(push = false) {
    if (dialog.open || returning || retired || !root.isConnected ||
        !inspect.getClientRects().length) return;
    dispose();
    if (quick) link.querySelector('img').src = url('/static/aura-on.webp');
    dialog.showModal();
    if (push && !ownsStep()) {
      try { history.pushState({...history.state,orysaAuraInspector:{id:inspectorStep,url:location.href}}, '', location.href); }
      catch {} // Closing is still available when the history API is blocked.
    }
    status.textContent = t('Завантажуємо 3D…','Loading 3D…');
    const job = task = new AbortController();
    const timeout = setTimeout(() => { if (job === task) fallback(); }, 15000);
    let model;
    try {
      const api = await import(url('/static/runway-3d.js'));
      if (job.signal.aborted) return;
      const response = await fetch(url('/static/models/orysa-aura.glb'), {signal:job.signal});
      if (!response.ok) throw Error();
      const data = await response.arrayBuffer();
      if (job.signal.aborted) return;
      const {scene} = await new api.GLTFLoader().parseAsync(data,'');
      model = scene;
      if (job.signal.aborted || !dialog.open || retired || !root.isConnected) return;
      display = renderer(api,model,orbit,fallback,lit);
      model = null; // Ownership passes to the renderer only after it is ready.
      display.draw(0,lit);
      orbit.classList.add('aura-live');
      left.disabled = right.disabled = false;
      status.textContent = t('Проведіть пальцем або скористайтеся стрілками','Swipe or use the arrows to rotate');
    } catch {
      if (job === task) fallback();
    } finally {
      if (model) releaseModel(model);
      clearTimeout(timeout);
    }
  }
  inspect.onclick = () => openInspector(true);
  function syncInspector() {
    const closed = returning;
    returning = false;
    if (retired || !root.isConnected) return;
    if (ownsStep()) openInspector();
    else if (dialog.open || closed) closeInspector();
  }
  window.addEventListener('popstate', syncInspector);

  const inside = () => location.hash === '#world-room';
  function update() {
    if (retired || !root.isConnected) return;
    const actor = hero.querySelector('.pm-set:not([hidden])');
    const visible = inside() && !root.hidden && !['penthouse','riviera'].includes(stage.dataset.preview) &&
      (!['penthouse','riviera'].includes(stage.dataset.scene) || new URLSearchParams(location.search).get('room') === 'aura');
    if (stage.dataset.scene !== place) {
      place = stage.dataset.scene;
      active = false;
      save(':scene','');
    }
    const show = visible && active;
    const full = !actor || actor.dataset.frame === '0';
    switcher.hidden = !visible;
    switcher.setAttribute('aria-pressed',String(active));
    hero.classList.toggle('aura-active',show);
    hero.classList.toggle('aura-wide',show && full);
    pins.hidden = !show || !full;
    if (show) {
      const parent = actor || stage;
      if (art.parentElement !== parent) {
        parent.insertBefore(art, parent.querySelector(':scope > .pm-plane, :scope > .loft-identity'));
        light();
      }
    } else {
      art.remove();
      closeInspector(false,false);
      if (ownsStep()) clearStep();
    }
  }
  switcher.onclick = () => {
    active = !active;
    if (!active) {
      const current = new URL(location.href);
      if (current.searchParams.get('room') === 'aura') {
        current.searchParams.delete('room');
        history.replaceState(history.state,'',current);
      }
    }
    save(':scene',active ? place : '');
    update();
  };
  const observer = new MutationObserver(update);
  observer.observe(hero,{subtree:true,childList:true,attributes:true,attributeFilter:['data-frame','data-scene','data-preview']});
  window.addEventListener('hashchange',update);
  function restoreLight() {
    const saved = read(':light',lit ? '1' : '0') === '1';
    if (saved !== lit) { lit = saved; light(); }
  }
  window.addEventListener('storage', event => {
    if (event.key === key + ':light') restoreLight();
  });
  window.addEventListener('pageshow',() => { if (!retired) { restoreLight(); update(); syncInspector(); } });
  window.addEventListener('pagehide',() => { if (dialog.open) dialog.close(); dispose(); });
  window.addEventListener('orysa:depart',() => {
    retired = true;
    observer.disconnect();
    if (dialog.open) dialog.close();
    dispose();
    dialog.remove();
    prefetched = null;
  },{once:true});
  update();
  syncInspector();
}

// A short, retargetable easing track, independent of frame rate. A gesture
// can interrupt it at the exact sampled position; an unchanged target never
// restarts an animation when the other track changes.
export function auraTrack(initial) {
  let from = initial, target = initial, started = 0, duration = 0;
  const sample = now => {
    const p = duration ? Math.max(0,Math.min(1,(now-started)/duration)) : 1;
    const progress = 1-Math.pow(1-p,3);
    return {value:from+(target-from)*progress, active:p<1};
  };
  return {
    sample,
    aim(next,now,ms = 0) {
      if (next === target && ms) return;
      from = sample(now).value;
      target = next;
      started = now;
      duration = next === from ? 0 : ms;
    },
    finish() { from = target; duration = 0; }
  };
}

// Aborted GLTF parses and failed WebGL allocation still own CPU-side
// geometry, materials and textures. Dispose each resource exactly once.
export function releaseModel(model) {
  const geometries = new Set(), materials = new Set(), textures = new Set();
  model.traverse(o => {
    if (!o.isMesh) return;
    if (o.geometry) geometries.add(o.geometry);
    for (const material of Array.isArray(o.material) ? o.material : [o.material]) {
      if (!material || materials.has(material)) continue;
      materials.add(material);
      for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
    }
  });
  for (const texture of textures) texture.dispose();
  for (const material of materials) material.dispose();
  for (const geometry of geometries) geometry.dispose();
}

// Share Orysa's GLTFLoader and shaders. Render while input or the short
// transition is active, then stop; no permanent animation loop.
export function renderer(api, model, host, fallback, initialLight) {
  const glow = model.getObjectByName('Aura_glow');
  const bulb = model.getObjectByName('Aura_light');
  if (!glow || !bulb?.isPointLight) throw Error();
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});
  if (!context) throw Error();
  let engine, resize, frame = null, disposed = false;
  const angle = auraTrack(0), intensity = auraTrack(initialLight ? 1 : 0);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let angleTarget = 0, renderedAngle = 0, lightTarget = initialLight;
  function stop() {
    if (disposed) return;
    disposed = true;
    resize?.disconnect();
    if (frame !== null) cancelAnimationFrame(frame);
    frame = null;
    canvas.removeEventListener('webglcontextlost',fallback);
    canvas.remove();
    engine?.dispose();
    if (engine) engine.forceContextLoss();
    else context.getExtension('WEBGL_lose_context')?.loseContext();
  }
  try {
    engine = new api.WebGLRenderer({canvas,context,alpha:true,antialias:true});
    const scene = new api.Scene();
    const camera = new api.PerspectiveCamera(32,1,.05,15);
    camera.position.set(-1.12,1.57,4.28);
    camera.lookAt(0,.93,0);
    scene.add(model);
    for (const [color, intensity, x,y,z] of [
      [0xffefd9,2.2,-3,5,4], [0xd7d9ff,1.25,4,2,2], [0xffbb89,2.1,1,4,-4],
      [0xffdecf,.48,-2,-2,2]]) {
      const sun = new api.DirectionalLight(color,intensity);
      sun.position.set(x,y,z);
      scene.add(sun);
    }
    model.traverse(o => {
      for (const material of o.isMesh ? (Array.isArray(o.material) ? o.material : [o.material]) : []) {
        if (material?.metalness > .7) {
          // Approximate a softbox without downloading an environment map.
          material.metalness = .53;
          material.roughness = .36;
        }
      }
    });
    function schedule() {
      if (disposed || frame !== null) return;
      frame = requestAnimationFrame(now => {
        frame = null;
        if (disposed || !canvas.isConnected) return;
        if (reduced.matches) { angle.finish(); intensity.finish(); }
        const a = angle.sample(now), b = intensity.sample(now);
        const moving = a.active || b.active;
        const size = Math.min(moving ? 768 : 1440,
          Math.ceil(host.clientWidth*Math.min(moving ? 1.5 : 3,devicePixelRatio || 1)));
        if (!size) return;
        try {
          if (canvas.width !== size || canvas.height !== size) engine.setSize(size,size,false);
          model.rotation.y = a.value;
          glow.visible = bulb.visible = b.value > .015;
          bulb.intensity = b.value * 2.25;
          engine.render(scene,camera);
          renderedAngle = a.value;
          if (moving) schedule();
        } catch { fallback(); }
      });
    }
    resize = new ResizeObserver(schedule);
    resize.observe(host);
    canvas.addEventListener('webglcontextlost',fallback);
    host.append(canvas);
    return {
      angle() { return renderedAngle; },
      draw(next,lit,{animateAngle=false,animateLight=false}={}) {
        const now = performance.now();
        if (next !== angleTarget) {
          angleTarget = next;
          angle.aim(next,now,animateAngle && !reduced.matches ? 200 : 0);
        }
        if (lit !== lightTarget) {
          lightTarget = lit;
          intensity.aim(lit ? 1 : 0,now,animateLight && !reduced.matches ? 220 : 0);
        }
        schedule();
      },
      dispose() {
        if (disposed) return;
        try { stop(); } finally { releaseModel(model); }
      }
    };
  } catch (error) {
    stop();
    throw error;
  }
}
