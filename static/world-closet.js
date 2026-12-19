// This layer belongs to the profile. Both the room and the editor keep
// their own camera and unsaved state while the wardrobe is open.
(() => {
  const root = document.querySelector('#world-room[data-collection]');
  if (!root) return;
  const canvas = root.querySelector('[data-avatar-hero]');
  const {items, looks, favorite, models} = JSON.parse(root.dataset.collection);
  const uk = document.documentElement.lang === 'uk';
  const t = (ua,en) => uk ? ua : en;
  const title = t('Гардероб','Wardrobe');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const coats = studioCoats.map(([key,ua,en]) => [key,t(ua,en)]);
  const slots = {coats:t('Куртки','Jackets'), top:t('Верх','Tops'), bottoms:t('Низ','Bottoms'),
    shoes:t('Взуття','Shoes'), accessory:t('Аксесуари','Accessories'),
    hair_style:t('Волосся','Hair'), scene:t('Сцена','Scene')};
  const nameOf = ([field,key,label]) => {
    const entry = stylePieces.find(p => p[0] === key);
    return entry ? entry[uk ? 1 : 2] : uk ? label : key.replaceAll('_',' ');
  };
  const open = document.createElement('a');
  open.href = '#wardrobe';
  open.className = 'loft-wardrobe';
  open.innerHTML = worldIcon('hanger') + title;
  root.querySelector('.loft-actions').append(open);
  const room = open.cloneNode(true);
  room.className = 'loft-room-closet';
  root.querySelector('.loft-hero').append(room);
  root.querySelector('.world-customize')?.remove();

  const modal = document.createElement('dialog');
  modal.className = 'profile-wardrobe';
  modal.setAttribute('aria-labelledby','closet-heading');
  const icon = worldIcon;
  modal.innerHTML = `
    <div class="wc-stage">
      <div class="wc-camera"><div class="wc-photos"></div></div>
      <div class="wc-display"></div>
      <button class="piece-pin" aria-pressed="false"><span></span></button>
    </div>
    <div class="wc-head">
      <a href="/" class="wc-logo"><img src="/static/orbit.svg" alt="">Orysa</a>
      <button class="wc-inventory wc-glass" aria-expanded="false" aria-controls="wc-tabs"
        aria-label="${t('Мої речі','My items')}">${icon('hanger')}</button>
      <button class="wc-close wc-glass" autofocus aria-label="${t('Закрити','Close')}">${icon('close')}</button>
    </div>
    <div class="wc-bottom">
      <button class="wc-person wc-glass" hidden aria-pressed="false"></button>
      <div class="wc-message" role="status"></div>
      <div class="wc-tray wc-glass">
        <div class="wc-actions">
          <h2 id="closet-heading">${title}</h2>
          <a class="wc-shop">${t('У магазин','Shop')}${icon('next')}</a>
          <button class="wc-save"></button>
        </div>
        <div id="wc-tabs" hidden></div>
        <div class="wc-rack" role="group" aria-label="${t('Оберіть річ','Choose an item')}"></div>
      </div>
      <nav aria-label="${title}" class="wc-dock wc-glass">
        <a href="/">${icon('home')}${t('Стрічка','Feed')}</a>
        <a href="/search">${icon('search')}${t('Пошук','Search')}</a>
        <a href="/messages">${icon('chat')}${t('Чати','Chats')}</a>
        <button aria-current="page">${icon('profile')}${t('Профіль','Profile')}</button>
      </nav>
    </div>`;
  document.body.append(modal);
  const $ = selector => modal.querySelector(selector);
  const rack = $('.wc-rack'), tabs = $('#wc-tabs'), save = $('.wc-save');
  const photos = $('.wc-photos'), pin = $('.piece-pin'), stage = $('.wc-stage');
  const display = $('.wc-display'), shop = $('.wc-shop'), message = $('.wc-message');
  const person = $('.wc-person');
  let onAvatar = false;
  person.onclick = () => {
    if (busy) return;
    onAvatar = !onAvatar;
    select(pending);
  };
  let saved = JSON.parse(canvas.getAttribute('data-avatar-3d'));
  let draft, outfitDraft, previews, slot, choices, selected, pending, busy = false, loading = false;
  let token = 0, timer, back = '', viewer, runway, angle;
  let preferred = favorite ?? Math.max(0,coats.findIndex(([key]) => key === saved.top));

  // An owner-only campaign preview must never replace a pinned photo,
  // an active 3D cover or a custom public identity.
  function previewCoat() {
    const at = coats.findIndex(([key]) => key === saved.top);
    root.querySelector('.wc-cover')?.remove();
    if (at < 0 || root.dataset.portrait || root.querySelector('.loft-cover')) return;
    const link = open.cloneNode(false);
    link.className = 'wc-cover';
    link.setAttribute('aria-label',title+' · '+coats[at][1]);
    const photo = new Image();
    photo.alt = coats[at][1];
    photo.src = '/static/sofia-'+at+'.webp';
    photo.onerror = () => link.remove();
    const badge = document.createElement('span');
    badge.textContent = t('Лише ви','Only you');
    link.append(photo,badge);
    root.querySelector('.loft-hero').append(link);
  }
  previewCoat();

  function notice(text) {
    clearTimeout(timer);
    message.textContent = text;
    if (text) timer = setTimeout(() => message.textContent = '', 4000);
  }
  function stop() {
    viewer?.stop();
    runway?.dispose();
    viewer = runway = null;
    display.replaceChildren();
    display.className = 'wc-display';
  }
  function zoom(active) {
    stage.classList.toggle('zoom-piece',active);
    pin.setAttribute('aria-pressed',String(active));
  }
  function expand(active) {
    tabs.hidden = !active;
    $('.wc-inventory').setAttribute('aria-expanded',String(active));
    if (active) tabs.querySelector('[aria-pressed="true"]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  $('.wc-inventory').onclick = () => expand(tabs.hidden);
  pin.onclick = () => zoom(!stage.classList.contains('zoom-piece'));

  function sync() {
    const preview = slot === 'models';
    const locked = items.some(([field,key,,owned]) => !owned && draft[field] === key);
    const unchanged = Object.keys(saved).every(k => draft[k] === saved[k]);
    save.disabled = preview || busy || loading || locked || unchanged;
    save.hidden = preview;
    save.textContent = busy ? t('Зберігаю…','Saving…') : locked ? t('Закрито','Locked') :
      unchanged && !loading ? t('Збережено','Saved') : t('Зберегти','Save');
    save.title = locked ? t('Спочатку додайте річ у магазині','Get the item in the shop first') : '';
    Array.from(rack.children).forEach((b,i) => {
      b.setAttribute('aria-pressed', String(i === selected));
      b.disabled = busy;
    });
    modal.setAttribute('aria-busy',String(loading || busy));
  }

  // Try a complete runway look on its own actor. For individual inventory
  // pieces use the owner's rig, with a static fallback on non-WebGL devices.
  async function renderOther(id, key, label) {
    photos.replaceChildren();
    if (slot === 'looks') {
      stop();
      angle = 0;
      const poster = new Image();
      poster.alt = label;
      poster.src = versioned('/static/runway-' + key + '.webp');
      display.classList.add('wc-runway');
      display.append(poster);
      const mod = await import(versioned('/static/runway-3d.js'));
      if (id !== token) return;
      runway = mod.viewer(assetV,{preview:true});
      await runway.select(display,Number(key)-1);
    } else if (slot === 'models' || (!onAvatar && ['top','bottoms','shoes'].includes(slot))) {
      stop();
      const poster = document.createElement('div');
      display.append(poster);
      if (models[key]) {
        const img = new Image();
        img.src = versioned('/static/item-'+key+'.png');
        img.alt = label;
        poster.append(img);
      } else {
        addGarmentPicture(poster,key);
        poster.append(label);
      }
      const file = {hoodie:'top-hoodie',shirt:'top-shirt',tshirt:'top-tshirt',
        boots:'shoes-boots',jeans:'bottoms-jeans',shorts:'bottoms-shorts',skirt:'bottoms-skirt'}[key];
      if (!models[key] && !file) return;
      const product = models[key] || {src:'/static/models/'+file+'.glb',finish:'fabric',
        color:draft[{top:'top_color',bottoms:'bottom_color',shoes:'shoe_color'}[slot]]};
      await loadAvatarChunks();
      if (id !== token) return;
      const target = document.createElement('canvas');
      target.setAttribute('aria-label',label);
      display.append(target);
      const instance = await window.OrysaAvatar3D.mountItem3D(target,{...product,src:versioned(product.src)});
      if (id !== token) { instance.stop(); return; }
      viewer = instance;
      poster.remove();
    } else {
      if (!viewer?.setConfig) {
        stop();
        const poster = document.createElement('div');
        addGarmentPicture(poster,key);
        poster.append(label);
        const target = document.createElement('canvas');
        target.setAttribute('aria-label',label);
        display.append(poster,target);
        await loadAvatarChunks();
        if (id !== token) return;
        const instance = await window.OrysaAvatar3D.mountAvatar3D(target,{...draft});
        if (id !== token) { instance.stop(); return; }
        viewer = instance;
        poster.remove();
      } else {
        await viewer.setConfig({...draft});
        if (id !== token) return;
      }
      window.OrysaApplyFaceShape(viewer,draft);
      display.querySelector('canvas').setAttribute('aria-label',label);
    }
  }

  async function select(index) {
    if (busy || !choices[index]) return;
    pending = index;
    const id = ++token;
    const [key,label] = choices[index];
    notice('');
    loading = true;
    sync();
    if (slot === 'coats') {
      const image = new Image();
      image.src = '/static/sofia-' + index + '.webp';
      image.alt = t('Софія · ','Sofia · ') + label;
      image.draggable = false;
      try { await image.decode(); }
      catch {
        if (id !== token) return;
        loading = false;
        notice(t('Не вдалося завантажити. Торкніться речі ще раз.','Could not load. Tap the item again.'));
        sync();
        return;
      }
      if (id !== token) return;
      stop();
      draft = {...saved,top:key,top_color:studioCoats[index][3]};
      pin.firstElementChild.textContent = label;
      pin.setAttribute('aria-label',t('Деталі · ','Details · ')+label);
      revealCoat(photos,image,index < selected,reduced.matches || index === selected);
    } else {
      if (slot === 'looks') draft = {...saved,...looks[Number(key)-1]};
      else if (slot !== 'models') draft[slot] = key;
      try { await renderOther(id,key,label); }
      catch {
        if (id !== token) return;
        notice(t('3D недоступне. Показано прев’ю.','3D unavailable. Showing preview.'));
      }
      if (id !== token) return;
    }
    selected = index;
    if (['coats','looks','models'].includes(slot)) previews[slot] = key;
    person.hidden = !['top','bottoms','shoes'].includes(slot);
    person.setAttribute('aria-pressed',String(onAvatar));
    person.textContent = onAvatar ? t('Тільки річ','Item only') : t('На моєму аватарі','On my avatar');
    shop.href = slot === 'models' ? '/marketplace?cat=items' : slot === 'looks' ? '/shop/runway?look='+key : '/shop?piece='+encodeURIComponent(key);
    shop.setAttribute('aria-label',label+t(' у магазині',' in shop'));
    loading = false;
    sync();
  }

  function show(next,key) {
    if (busy) return;
    // A campaign or runway preset saves on its own. Browsing either, or the
    // read-only 3D shelf, must not replace the outfit being assembled.
    draft = next === 'coats' || next === 'looks' ? {...saved} : outfitDraft;
    key ??= previews[next] ?? (next === 'coats' ? coats[preferred][0] : draft[next]);
    slot = next;
    person.hidden = true;
    stage.dataset.mode = slot;
    rack.dataset.mode = slot;
    pin.hidden = slot !== 'coats';
    zoom(false);
    for (const b of tabs.children) b.setAttribute('aria-pressed',String(b.dataset.slot === slot));
    choices = slot === 'coats' ? coats : slot === 'models'
      ? [['jacket',t('Куртка','Jacket')],['sneakers',t('Кросівки','Sneakers')],['dress',t('Сукня','Dress')]]
      : slot === 'looks'
      ? looks.map((look,i) => [String(i+1),t('Образ ','Look ')+(i+1)])
      : items.filter(([field,value]) => field === slot && !coats.some(([coat]) => coat === value))
        .map(row => [row[1],nameOf(row),row[3]]);
    selected = -1;
    rack.replaceChildren();
    choices.forEach(([value,label,owned],i) => {
      const b = document.createElement('button');
      b.dataset.piece = value;
      b.setAttribute('aria-label',label);
      b.title = label;
      if (slot === 'looks' || slot === 'models') {
        const img = new Image();
        img.src = versioned(slot === 'looks' ? '/static/runway-'+value+'.webp' : '/static/item-'+value+'.png');
        img.alt = '';
        b.append(img);
      } else addGarmentPicture(b,value);
      if (slot !== 'coats') {
        const caption = document.createElement('span');
        caption.className = 'wc-caption';
        caption.textContent = (owned === false ? '◇ ' : '')+label;
        b.append(caption);
      }
      b.onclick = () => { if (selected !== i || loading) select(i); };
      rack.append(b);
    });
    const at = Math.max(0,choices.findIndex(([value]) => value === key));
    rack.children[at].scrollIntoView({block:'nearest',inline:'center'});
    select(at);
  }
  for (const [key,label] of Object.entries({...slots,looks:t('Подіум','Runway'),models:t('3D-речі','3D items')})) {
    const b = document.createElement('button');
    b.dataset.slot = key;
    b.textContent = label;
    b.onclick = () => {
      if (slot !== key) show(key);
    };
    tabs.append(b);
  }

  save.onclick = async () => {
    if (busy || save.disabled) return;
    busy = true;
    sync();
    try {
      const data = await postJson('/avatar/save',{avatar:draft,previous:saved});
      if (!data.ok || !data.avatar) throw Error();
      saved = data.avatar;
      draft = outfitDraft = {...saved};
      if (slot === 'coats') preferred = selected;
      previewCoat();
      canvas.setAttribute('data-avatar-3d',JSON.stringify(saved));
      canvas.orysaViewer?.setConfig({...saved});
      canvas.dispatchEvent(new CustomEvent('orysa-saved',{detail:saved}));
      if (slot === 'coats') {
        const editor = document.getElementById('portrait-editor');
        if (editor?.dataset.settings) {
          const cfg = JSON.parse(editor.dataset.settings);
          if (cfg.model === 7 || root.dataset.revision === '0') {
            editor.dataset.settings = JSON.stringify({...cfg,model:7,tone:preferred+1});
          }
        }
        root.dispatchEvent(new CustomEvent('coat-saved',{detail:preferred+1}));
      }
      notice(root.dataset.portrait
        ? t('Гардероб збережено. Обкладинку можна змінити в 3D-студії.',
            'Wardrobe saved. Edit your cover in the 3D studio.')
        : t('Образ збережено','Look saved'));
    } catch (e) {
      if (e.status === 409) notice(t('Образ змінився в іншій вкладці. Оновіть сторінку.','Your look changed in another tab. Reload the page.'));
      else notice(e.rejected ? e.message : t('Не вдалося зберегти. Спробуйте ще.','Could not save. Try again.'));
    } finally {
      busy = false;
      sync();
    }
  };

  function step(by) {
    if (busy || !choices) return;
    const at = (pending + by + choices.length) % choices.length;
    rack.children[at].scrollIntoView({block:'nearest',inline:'nearest'});
    select(at);
  }
  let pointer, lastWheel = 0;
  stage.onpointerdown = e => {
    if (e.target.closest('button') || !e.isPrimary || e.button !== 0 || !['coats','looks'].includes(slot)) return;
    pointer = [e.clientX,e.clientY,angle];
    stage.setPointerCapture(e.pointerId);
  };
  stage.onpointermove = e => {
    if (pointer && slot === 'looks') {
      angle = pointer[2] + (e.clientX - pointer[0]) * .014;
      runway?.turn(angle);
    }
  };
  stage.onpointercancel = () => pointer = null;
  stage.onpointerup = e => {
    if (!pointer) return;
    const x = e.clientX - pointer[0], y = e.clientY - pointer[1];
    pointer = null;
    if (slot === 'coats' && Math.abs(x) > Math.max(35,Math.abs(y))) step(x < 0 ? 1 : -1);
  };
  stage.addEventListener('wheel',e => {
    if (e.ctrlKey || slot !== 'coats' || Math.abs(e.deltaY)<10 || performance.now()-lastWheel < 600) return;
    lastWheel = performance.now();
    step(Math.sign(e.deltaY));
  },{passive:true});
  modal.onkeydown = e => {
    if (e.altKey || e.metaKey || e.ctrlKey || busy) return;
    const delta = {ArrowLeft:-1,ArrowRight:1,Home:-pending,End:choices.length-1-pending}[e.key];
    if (!Number.isInteger(delta)) return;
    e.preventDefault();
    step(delta);
    rack.children[pending].focus({preventScroll:true});
  };

  const routePattern = /^#(?:wardrobe|piece=([a-z0-9_]{1,48})|outfit=([1-6]))$/;
  function route(event) {
    const match = routePattern.exec(location.hash);
    if (!match) {
      if (!modal.open) return;
      token++;
      stop();
      photos.replaceChildren();
      modal.close();
      return;
    }
    if (busy) return;
    if (!modal.open) {
      back = event?.oldURL ? new URL(event.oldURL).hash : '';
      if (routePattern.test(back)) back = '';
      modal.showModal();
    }
    outfitDraft = {...saved};
    previews = {};
    const key = match[1], outfit = match[2];
    const piece = items.find(row => row[1] === key);
    const group = outfit ? 'looks' : key === 'dress' ? 'models' : !piece || coats.some(([item]) => item === key) ? 'coats' : piece[0];
    onAvatar = false;
    show(group,outfit || (key === 'dress' ? key : piece?.[1]) || coats[preferred][0]);
    expand(group !== 'coats');
  }
  function close(hash) {
    if (busy) return;
    if (stage.classList.contains('zoom-piece')) { zoom(false); return; }
    history.replaceState(history.state,'',location.pathname + location.search + hash);
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  }
  modal.oncancel = event => { event.preventDefault(); close(back); };
  $('.wc-close').onclick = () => {zoom(false); close(back);};
  $('.wc-dock button').onclick = () => {zoom(false); close('');};
  window.addEventListener('hashchange',route);
  window.addEventListener('pagehide',e => { if (!e.persisted) {token++;stop();} });
  route();
})();
