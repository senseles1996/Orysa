// Aura is an owner-only preview. The room uses two renders of the original
// meshes. Allocate an interactive 3D view only while the inspector is open.
export function interior(root, hero, url, t) {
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
  dialog.innerHTML = '<header><div><small>ORYSA  /  AURA</small><h2></h2></div></header>' +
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
  let display, task, origin, yaw = 0;
  function light() {
    for (const button of [power,toggle]) button.setAttribute('aria-pressed',String(lit));
    const src = url('/static/aura-' + (lit ? 'on' : 'off') + '.webp');
    art.querySelector('img').src = orbit.querySelector('img').src = src;
    art.classList.toggle('aura-lit',lit);
    dialog.classList.toggle('aura-lit',lit);
    display?.draw(yaw,lit);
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
  const turn = delta => {
    yaw = (yaw + delta) % (2*Math.PI);
    display?.draw(yaw,lit);
  };
  left.onclick = () => turn(-Math.PI/6);
  right.onclick = () => turn(Math.PI/6);
  orbit.onpointerdown = e => {
    if (!display || !e.isPrimary || e.button !== 0) return;
    orbit.setPointerCapture(e.pointerId);
    origin = e.clientX;
  };
  orbit.onpointermove = e => {
    if (origin == null || !orbit.hasPointerCapture(e.pointerId)) return;
    turn((e.clientX - origin)*5/orbit.clientWidth);
    origin = e.clientX;
  };
  orbit.onlostpointercapture = () => { origin = null; };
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
    orbit.classList.remove('aura-live');
    left.disabled = right.disabled = true;
  }
  function fallback() {
    dispose();
    status.textContent = t('Показано зображення. 3D-модель доступна за посиланням нижче.',
                           'Showing a still. The 3D model is available below.');
  }
  close.onclick = () => dialog.close();
  dialog.addEventListener('close', () => {
    if (!dialog.open) dispose();
  });
  inspect.onclick = async () => {
    if (dialog.open) return;
    dispose();
    if (quick) link.querySelector('img').src = url('/static/aura-on.webp');
    dialog.showModal();
    status.textContent = t('Завантажуємо 3D…','Loading 3D…');
    const job = task = new AbortController();
    const timeout = setTimeout(() => { if (job === task) fallback(); }, 15000);
    try {
      const api = await import(url('/static/runway-3d.js'));
      if (job.signal.aborted) return;
      const response = await fetch(url('/static/models/orysa-aura.glb'), {signal:job.signal});
      if (!response.ok) throw Error();
      const data = await response.arrayBuffer();
      if (job.signal.aborted) return;
      const {scene} = await new api.GLTFLoader().parseAsync(data,'');
      if (job.signal.aborted || !dialog.open) return;
      display = renderer(api,scene,orbit,fallback);
      display.draw(0,lit);
      orbit.classList.add('aura-live');
      left.disabled = right.disabled = false;
      status.textContent = t('Проведіть пальцем, щоб обернути','Swipe to rotate');
    } catch {
      if (job === task) fallback();
    } finally { clearTimeout(timeout); }
  };

  const inside = () => location.hash === '#world-room';
  function update() {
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
      if (dialog.open) dialog.close();
      dispose();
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
  window.addEventListener('pageshow',() => { restoreLight(); update(); });
  window.addEventListener('pagehide',() => { if (dialog.open) dialog.close(); dispose(); });
  update();
}

// Share Orysa's GLTFLoader and shaders. Render only on input, never a second
// animation loop. This context belongs to the dialog and is released on close.
function renderer(api, model, host, fallback) {
  const glow = model.getObjectByName('Aura_glow');
  const bulb = model.getObjectByName('Aura_light');
  if (!glow || !bulb?.isPointLight) throw Error();
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});
  if (!context) throw Error();
  const engine = new api.WebGLRenderer({canvas,context,alpha:true,antialias:true});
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
    if (o.isMesh && o.material.metalness > .7) {
      // Approximate a softbox without downloading an environment map.
      o.material.metalness = .53;
      o.material.roughness = .36;
    }
  });
  let frame;
  function schedule() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const size = Math.min(1440,Math.ceil(host.clientWidth*Math.min(3,devicePixelRatio || 1)));
      if (!size || !canvas.isConnected) return;
      if (canvas.width !== size || canvas.height !== size) engine.setSize(size,size,false);
      try { engine.render(scene,camera); } catch { fallback(); }
    });
  }
  const resize = new ResizeObserver(schedule);
  resize.observe(host);
  canvas.addEventListener('webglcontextlost',fallback);
  host.append(canvas);
  return {
    draw(angle,lit) {
      model.rotation.y = angle;
      glow.visible = bulb.visible = lit;
      bulb.intensity = lit ? 2.25 : 0;
      schedule();
    },
    dispose() {
      resize.disconnect();
      cancelAnimationFrame(frame);
      canvas.removeEventListener('webglcontextlost',fallback);
      canvas.remove();
      model.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
      engine.dispose();
      engine.forceContextLoss();
    }
  };
}
