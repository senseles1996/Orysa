// This layer belongs to the profile. Both the room and the editor keep
// their own camera and unsaved state while the wardrobe is open.
(() => {
  const root = document.querySelector('#world-room[data-collection]');
  if (!root) return;
  const inventory=JSON.parse(root.dataset.collection);
  const {items, looks, atelier=[], models, handle, colors, prices, lookNames, canPurchase, balance, outfit:initial} = inventory;
  // A late profile mount must see confirmed ownership and the last public
  // outfit, never the current fitting or a device-only actor.
  function publishInventory() {
    root.dataset.collection=JSON.stringify({...inventory,balance:wallet,outfit:saved});
  }
  root.addEventListener('world-daily',event=>{
    inventory.daily=event.detail;
    wallet=event.detail.balance;
    publishInventory();
    if(modal.open && choices && !personal)sync();
  });
  const uk = document.documentElement.lang === 'uk';
  const t = (ua,en) => uk ? ua : en;
  const title = t('Гардероб','Wardrobe');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const coats = studioCoats.map(([key,ua,en]) => [key,t(ua,en)]);
  const slots = {top:t('Верх','Tops'), coats:t('Куртки','Jackets'), bottoms:t('Низ','Bottoms'),
    shoes:t('Взуття','Shoes'), accessory:t('Аксесуари','Accessories'),
    hair_style:t('Волосся','Hair'), scene:t('Сцена','Scene')};
  const nameOf = ([field,key,label]) => {
    if(field==='scene' && key==='wardrobe_room')return t('Гардеробна','Dressing room');
    if(field==='scene' && key==='penthouse')return t('Пентхаус','Penthouse');
    if(field==='scene' && key==='riviera')return t('Рив’єра','Riviera');
    const entry = stylePieces.find(p => p[0] === key);
    return entry ? entry[uk ? 1 : 2] : uk ? label : key.replaceAll('_',' ');
  };
  const open = document.createElement('a');
  open.href = '#wardrobe';
  open.className = 'loft-wardrobe';
  open.innerHTML = worldIcon('hanger') + title;
  open.querySelector('svg').innerHTML = `
    <path d="M8 4l-5 3-2 5 4 2 2-3v9h10v-9l2 3 4-2-2-5-5-3c0 5-8 5-8 0Z" fill="currentColor" fill-opacity=".14"/>
    <path d="M12 9v11M9 4l3 5 3-5M14 12h1.5" />`;
  // Keep the same access to clothing and the catalog on both sides
  // of the room transition, including profiles without a saved actor.
  const styleBar=document.createElement('nav');
  styleBar.className='loft-style';
  styleBar.setAttribute('aria-label',t('Мій образ','My look'));
  const choose=root.querySelector('.loft-choose[href="#wardrobe"]');
  if(choose){
    open.classList.add('loft-choose');
    open.setAttribute('aria-label',t('Модель і гардероб','Model & wardrobe'));
    choose.remove();
  }
  open.classList.add('loft-room-closet');
  const storeLink=document.createElement('a');
  storeLink.href='/shop';
  storeLink.className='loft-store';
  storeLink.setAttribute('aria-label',t('Магазин','Shop'));
  storeLink.title=storeLink.getAttribute('aria-label');
  storeLink.innerHTML=worldIcon('hanger');
  storeLink.querySelector('path').setAttribute('d','M5 7.5h14l1.5 13h-17zM8.5 10V6a3.5 3.5 0 0 1 7 0v4');
  styleBar.append(open,storeLink);
  root.querySelector('.loft-hero').append(styleBar);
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
      <button class="wc-logo"><img src="/static/orbit.svg" alt=""><span aria-live="polite"></span></button>
      <button class="wc-walk wc-glass" hidden aria-pressed="false" type="button">
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="14" cy="3.5" r="1.8" fill="currentColor" stroke="none"/>
          <path d="m5 12 2-4 5-1.5 3.5 4.5 3.5 1M12 7l-2 7 4.5 3 .5 5M10 14l-2 4-4 3"/>
        </svg><span>${t('Хода','Walk')}</span>
      </button>
      <button type="button" class="wc-focus-scene wc-glass" hidden aria-pressed="false">
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">
          <path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>
        </svg>
      </button>
      <button class="wc-close wc-glass" autofocus aria-label="${t('Закрити','Close')}">${icon('close')}</button>
    </div>
    <div class="wc-bottom">
      <div class="wc-buttons">
        <a class="wc-mine wc-glass" href="/model#mine" hidden>${t('Мої 3D','My 3D')}${icon('next')}</a>
        <button class="wc-fit wc-glass" hidden aria-pressed="false"></button>
        <button class="wc-person wc-glass" hidden aria-pressed="false"></button>
        <button class="wc-buy wc-glass" hidden></button>
      </div>
      <div class="wc-message" role="status"></div>
      <div class="wc-tray wc-glass">
        <div class="wc-offer" id="wc-offer" role="status" hidden></div>
        <div class="wc-actions">
          <h2 id="closet-heading"><button class="wc-sections wc-inventory" aria-expanded="false" aria-controls="wc-tabs">${title}${icon('next')}</button></h2>
          <button type="button" class="wc-compare" hidden aria-pressed="false">
            <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round">
              <path d="M12 3v18M8 5H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h3M16 5h3a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-3"/>
            </svg><span></span>
          </button>
          <a class="wc-shop">${t('У магазин','Shop')}${icon('next')}</a>
          <a class="wc-create" hidden>${t('У студію','Studio')}${icon('next')}</a>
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
  const person = $('.wc-person'), wear=$('.wc-fit');
  const buy=$('.wc-buy'), account=$('.wc-logo span'), sections=$('.wc-sections');
  const offer=$('.wc-offer');
  const fullScene=$('.wc-focus-scene'), compare=$('.wc-compare');
  const shopBag=storeLink.firstElementChild.cloneNode(true);
  shopBag.setAttribute('viewBox','0 0 24 24');
  shopBag.setAttribute('aria-hidden','true');
  shopBag.classList.add('wc-bag');
  shop.append(shopBag);
  const owner=root.dataset.scan;
  const walk=$('.wc-walk');
  const create=$('.wc-create'),mine=$('.wc-mine');
  const cast=studioRoster.map(id=>[String(id),studioNames[id]]);
  const starter=JSON.parse(root.dataset.studio);
  const fields={top:'top_color',bottoms:'bottom_color',shoes:'shoe_color'};
  const coatIndex=key=>coats.findIndex(([v])=>key===v);
  const avatarGroup=key=>coatIndex(key)>=0?'coats':'top';
  let saved=initial;
  let wallet=balance, draft, outfit, slot, choices, pending, selected, variant, variantLook, studioTone;
  let busy=false, loading=false, failed=false, editorial=false, back='', timer;
  let sceneActor,locationArt,comparing=false;
  const sceneMode=()=>slot==='scene' && !!sceneActor;
  function focusScene(value) {
    modal.classList.toggle('wc-clear',value);
    fullScene.setAttribute('aria-pressed',String(value));
    const label=value?t('Показати панель сцен','Show scene panel'):t('На весь екран','Full view');
    fullScene.title=label;
    fullScene.setAttribute('aria-label',label);
    fullScene.querySelector('path').setAttribute('d',value?
      'M4 9h5V4m6 0v5h5m0 6h-5v5m-6 0v-5H4':'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5');
  }
  fullScene.onclick=()=>{
    if(sceneMode()&&!guarded()&&!loading)focusScene(!modal.classList.contains('wc-clear'));
  };
  // Compare changes the background and lighting only. Retain the selected
  // item, bill, outfit, angle, animation and mounted canvas throughout.
  compare.onclick=()=>{
    if(!sceneMode()||compare.disabled||guarded()||loading)return;
    comparing=!comparing;
    const key=comparing?saved.scene:draft.scene;
    sceneActor.previewScene?.(key);
    backdrop(key);
    sync();
  };
  function sceneStatus(tile,owned) {
    const amount=prices[tile.dataset.piece];
    const label=owned?t('У колекції','In collection'):
      amount&&canPurchase?amount+' OC':t('Огляд','Preview');
    const tag=document.createElement('small');
    tag.className='wc-scene-price';
    tag.textContent=label;
    tag.setAttribute('aria-hidden','true');
    tile.querySelector('.wc-scene-price')?.remove();
    tile.append(tag);
    tile.setAttribute('aria-description',label);
    tile.toggleAttribute('data-owned',owned);
  }
  function sceneControls(waiting) {
    const current=draft.scene===saved.scene;
    const displayed=comparing?saved.scene:draft.scene;
    const row=items.find(([field,id])=>field==='scene'&&id===displayed);
    const caption=(current||comparing)?t('Збережена сцена','Saved scene'):
      row?.[3]?t('У колекції','In collection'):
      canPurchase&&prices[displayed]?t('Баланс · ','Balance · ')+wallet+' OC':t('Лише перегляд','Preview only');
    const name=row?nameOf(row):displayed;
    account.textContent=name;
    const role=document.createElement('small');
    role.textContent=caption;
    account.append(role);
    account.title=name;
    compare.disabled=!!(waiting||failed||current);
    compare.setAttribute('aria-pressed',String(comparing));
    compare.querySelector('span').textContent=comparing?t('До вибору','Back to preview'):t('Порівняти','Compare');
    compare.title=comparing?t('Повернутися до вибраної сцени','Return to selected scene'):t('Порівняти зі збереженою сценою','Compare with saved scene');
    fullScene.disabled=!!waiting;
    if(comparing) {
      buy.hidden=shop.hidden=save.hidden=true;
    } else {
      shop.hidden=false;
      save.hidden=!buy.hidden;
    }
    for(const tile of rack.children) {
      tile.toggleAttribute('data-saved',tile.dataset.piece===saved.scene);
    }
  }
  let fitApi,store,fitting,layer,actor=0,flat=false,unsupported=false;
  let session,rotation,roomView,walking=false,paused=false;
  const activeFit=()=>!!(fitting&&layer);
  const isSet=()=>slot==='looks'||slot==='atelier';
  const isGarment=()=>isSet()||['top','bottoms','shoes','coats'].includes(slot);
  const fittingSlot=()=>slot==='coats'||isSet()?'top':slot;
  let token=0, visit=0, viewer, personal, shelf, studio;
  const tabsByKey=new Map();
  // A campaign photo is full-bleed. Its hot spot must still fit between
  // the account controls and the tray, even after expanding the categories.
  const tray=$('.wc-bottom');
  const space=new ResizeObserver(()=>{
    if(modal.open)modal.style.setProperty('--wc-tray',tray.offsetHeight+'px');
  });
  space.observe(tray);
  const locked=()=>items.filter(([field,key,,owned])=>!owned&&(layer||draft)[field]===key);
  const guarded=()=>busy||personal?.busy;
  function onActor(index) {
    actor=index;
    unsupported=false;
    if(personal)identifyPrivate();
    session?.remember(owner,shelf.active,actor);
  }
  function showWalk() {
    const view=personal||fitting;
    walk.hidden=!view||reduced.matches||!view.motion(walking);
    walk.setAttribute('aria-pressed',String(walking));
    walk.title=walking?t('Зупинити ходу','Stop walking'):t('Увімкнути ходу','Start walking');
    walk.setAttribute('aria-label',walk.title);
  }
  walk.onclick=()=>{
    if(guarded()||walk.hidden||loading)return;
    walking=!walking;
    showWalk();
  };
  reduced.addEventListener('change',showWalk);
  function notice(text) {
    clearTimeout(timer);
    message.textContent=text;
    if(text)timer=setTimeout(()=>message.textContent='',4500);
  }
  function identify(description) {
    account.textContent='@'+handle;
    const role=document.createElement('small');
    role.textContent=description;
    account.append(role);
  }
  function identifyPrivate() {
    const id=actor?shelf.active.partner:shelf.active.id;
    const name=shelf.items.find(item=>item.id===id)?.name || t('Мої 3D','My 3D');
    identify(t('Лише я · ','Only me · ')+name);
  }
  function showOffer(text) {
    offer.hidden=!text;
    offer.textContent=text;
    if(text)buy.setAttribute('aria-describedby',offer.id);
    else buy.removeAttribute('aria-describedby');
  }
  function stop(keepFit=false) {
    token++;
    if(modal.classList.contains('wc-scenery')) {
      comparing=false;
      focusScene(false);
      modal.classList.remove('wc-scenery');
      fullScene.hidden=compare.hidden=true;
      account.removeAttribute('title');
      rack.setAttribute('aria-label',t('Оберіть річ','Choose an item'));
      modal.setAttribute('aria-labelledby','closet-heading');
      modal.removeAttribute('aria-label');
      placeInventory();
    }
    if(personal)rotation=personal.rotation;
    if(!keepFit)walk.hidden=true;
    personal?.dispose();personal=null;
    if(keepFit) {
      fitting.zoom(false);
      layer=null;
    } else releaseFit();
    wear.hidden=true;
    modal.classList.remove('wc-fitting');
    studio?.unmount();studio=null;
    sceneActor?.unmount();sceneActor=null;
    modal.querySelectorAll('.wc-location').forEach(layer=>layer.remove());locationArt=null;
    viewer?.stop();viewer=null;
    if(!keepFit) {
      display.replaceChildren();
      display.className='wc-display';
    }
    photos.replaceChildren();
    pin.style.removeProperty('top');pin.style.removeProperty('left');
    stage.classList.remove('zoom-piece');
    pin.setAttribute('aria-pressed','false');
    pin.hidden=person.hidden=buy.hidden=create.hidden=mine.hidden=true;
    showOffer('');
    create.removeAttribute('href');
    shop.removeAttribute('aria-label');
    save.hidden=false;
    shop.hidden=false;
    shop.firstChild.nodeValue=t('У магазин','Shop');
    modal.removeAttribute('aria-busy');
    delete stage.dataset.detail;
  }
  function zoom(active) {
    if(personal)return personal.zoom(active);
    if(fitting)return fitting.zoom(active);
    stage.classList.toggle('zoom-piece',active);
    pin.setAttribute('aria-pressed',String(active));
    (studio||sceneActor)?.zoom(active);
  }
  function expand(active) {
    tabs.hidden=!active;
    sections.setAttribute('aria-expanded',String(active));
    if(active)tabs.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  // Scenes and compact landscape hide the title. Move the same button
  // into the header, preserving its expanded state and keyboard focus.
  const narrowTray=matchMedia('(max-width:680px) and (min-aspect-ratio:9/10)');
  function placeInventory(){
    const compact=narrowTray.matches||modal.classList.contains('wc-scenery');
    const host=$(compact?'.wc-head':'#closet-heading');
    if(!modal.classList.contains('wc-scenery')){
      if(compact){modal.removeAttribute('aria-labelledby');modal.setAttribute('aria-label',title);}
      else{modal.removeAttribute('aria-label');modal.setAttribute('aria-labelledby','closet-heading');}
    }
    if(sections.parentNode===host)return;
    const focused=document.activeElement===sections;
    sections.classList.toggle('wc-glass',compact);
    sections.innerHTML=compact?icon('hanger'):title+icon('next');
    if(compact) {
      sections.setAttribute('aria-label',t('Мої речі','My items'));
      $('.wc-close').before(sections);
    } else {
      sections.removeAttribute('aria-label');
      host.append(sections);
    }
    if(focused)sections.focus({preventScroll:true});
  }
  narrowTray.addEventListener('change',placeInventory);
  placeInventory();
  sections.onclick=()=>expand(tabs.hidden);
  pin.onclick=()=>zoom(!stage.classList.contains('zoom-piece'));
  function price() {
    const need=locked();
    const amount=need.reduce((n,row)=>n+(prices[row[1]]||0),0);
    return {need,total:slot==='looks'&&need.length===3 ? amount-Math.floor(amount/10):amount};
  }
  function sync() {
    if(personal)return;
    // Atelier dyes are personal fits. On incompatible models the same
    // exact pieces stay browsable without overwriting the public avatar.
    const preview=slot==='models'||slot==='choose'||editorial||studio?.posterOnly||
      (slot==='atelier'&&!activeFit());
    if(studio?.posterOnly)notice(t('Статичний перегляд. Для зміни кольору потрібен WebGL 2.','Still preview. Color changes require WebGL 2.'));
    const unavailable=studio&&!studio.ready&&!studio.failed;
    const blocked=failed||studio?.failed;
    const unchanged=activeFit()?Object.entries(layer).every(([k,v])=>shelf.active[actor?'partnerFit':'fit']?.[k]===v):
      studio?studioTone===studio.tone:Object.keys(saved).every(k=>draft[k]===saved[k]);
    const {need,total}=studio||preview?{need:[],total:0}:price();
    const waiting=busy||loading||unavailable;
    save.hidden=preview;
    save.disabled=!!(waiting||blocked||need.length||unchanged||studio&&!studio.canSave);
    save.textContent=busy?t('Зачекайте','Wait'):blocked?t('Недоступно','Unavailable'):
      waiting?'…':need.length?t('Закрито','Locked'):
      activeFit()?(unchanged?t('Одягнено','Wearing'):t('Одягнути','Wear')):
      unchanged?t('Збережено','Saved'):t('Зберегти','Save');
    create.hidden=slot!=='choose'||waiting||failed;
    mine.hidden=!owner||!(slot==='choose'||isGarment()&&!editorial&&(!shelf?.active||unsupported));
    // These combinations share SKUs with SS27, but have no bundle price.
    buy.hidden=!!(slot==='atelier'||waiting||failed||!need.length||!total||!canPurchase);
    buy.textContent=total>wallet?t('До місій','View missions'):
      t('Купити','Buy')+(need.length>1?' × '+need.length:'')+' · '+total+' OC';
    wear.disabled=person.disabled=busy||loading;
    modal.classList.toggle('wc-fitting',activeFit());
    if(activeFit()&&!buy.hidden)save.hidden=true;
    if(sceneMode())sceneControls(waiting);
    // Keep the amount separate from the next action. A comparison, expired
    // preview or completed purchase must never retain an earlier price.
    if(slot==='atelier'&&need.length)showOffer(t('У магазині · ','Shop · ')+need.map(nameOf).join(', '));
    else if(buy.hidden)showOffer('');
    else if(total>wallet)showOffer(t('Ціна ','Price ')+total+' OC · '+t('Бракує ','Short by ')+(total-wallet)+' OC');
    else if(activeFit())showOffer(t('Після купівлі натисни «Одягнути»','Choose Wear after purchase'));
    else if(slot==='scene')showOffer(t('Після купівлі натисни «Зберегти»','Choose Save after purchase'));
    else showOffer(t('До колекції · 3D-образ не зміниться','Collection only · Your 3D look stays the same'));
    for(const [i,b] of Array.from(rack.children).entries()){
      b.setAttribute('aria-pressed',String(i===selected));
      b.disabled=!!(busy||studio?.failed||studio?.posterOnly);
    }
    modal.setAttribute('aria-busy',String(!!waiting));
  }

  // These collection options have no garment mesh. Use a symbol for each
  // style, not a picture of the unrelated shirt in the current outfit.
  const symbols={
    none:'M4 4l16 16M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
    glasses:'M2 10h8v2a4 4 0 0 1-8 0zm12 0h8v2a4 4 0 0 1-8 0zM10 12q2-2 4 0M2 10l2-5m18 5-2-5',
    sunglasses:'M2 9h8v2a4 4 0 1 1-8 0zm12 0h8v2a4 4 0 1 1-8 0zM10 11q2-2 4 0M1 9h22',
    cap:'M3 15v-2a9 9 0 0 1 18 0v2M3 15c9-2 15-2 18 0l-5 3c-2 1-8-1-13-3ZM12 4q4 2 3 9',
    headphones:'M3 15v-3a9 9 0 0 1 18 0v3M7 13H5a2 2 0 0 0-2 2v3a3 3 0 0 0 3 3h1zm10 0h2a2 2 0 0 1 2 2v3a3 3 0 0 1-3 3h-1z',
    backpack:'M9 5a3 3 0 0 1 6 0M4 12a8 8 0 0 1 16 0v7q0 3-3 3H7q-3 0-3-3zm3 10v-8h10v8M7 17h10M10 9h4',
    watch:'M19 12a7 7 0 1 1-14 0 7 7 0 1 1 14 0M8 6l1-5h6l1 5m0 12-1 5H9l-1-5m4-10v4l3 2',
    short:'M4 14V9C4 1 16 1 20 6l-2 1 2 2v5l-4-5c-2 3-7 1-9 2Z',
    long:'M5 20c3-7-4-17 7-17S16 13 19 20l-4-1-1-8-3-4c-1 6-4 1-2 12Z',
    bun:'M9 7a4 4 0 1 1 6 0m-11 9Q3 6 12 6t8 10l-8-6Z',
    mohawk:'M9 14 7 9l3-1-1-5 4 2 3-3-1 6 2 2-3 4-2-5Z',
    bald:'M5 13C4 1 20 1 19 13',
    buzz:'M5 13C4 1 20 1 19 13l-2-4H7Z',
    ponytail:'M4 15C1 4 13 1 17 8l-2 5-6-4ZM17 8q7-1 5 6t0 7q-6-3-5-8Z'
  };
  function sample(field,key) {
    const tile=document.createElement('span');
    tile.setAttribute('aria-hidden','true');
    if(field==='scene'){
      tile.className='wc-scene room-art';
      tile.dataset.scene=key;
    } else {
      tile.className='wc-symbol';
      const hair=field==='hair_style';
      const filled=hair&&key!=='bald'||key==='sunglasses';
      tile.innerHTML=`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3"
        stroke-linecap="round" stroke-linejoin="round">
        ${hair?'<path d="M5 12q1 9 7 9t7-9"/>':''}
        <path d="${symbols[key]||''}" fill="${filled?'currentColor':'none'}"/></svg>`;
    }
    return tile;
  }

  // Inventory pieces do not share a rig with studio scans or imported GLBs.
  // Keep the set editable as individual cutouts. Never instantiate a second
  // character or write a garment selection to a portrait or private record.
  function layout(key) {
    const board=document.createElement('div');
    board.className='wc-layout';
    board.dataset.config=JSON.stringify(draft);
    const field=fittingSlot();
    const detail=!(field in fields);
    if(detail)stage.dataset.detail=field;
    const order=detail?[field]:[field,...Object.keys(fields).filter(k=>k!==field)];
    for(const [index,k] of order.entries()) {
      const value=draft[k],row=items.find(([f,v])=>f===k&&v===value);
      const card=document.createElement('button');
      card.type='button';
      card.dataset.item=value;
      card.dataset.field=k;
      const label=row?nameOf(row):value;
      card.setAttribute('aria-label',label);
      // Shared SKUs can have several dyes. Match both the item and colour,
      // including after switching tabs or opening a previously saved set.
      let number=slot==='looks'?Number(key):variant;
      if(detail)card.append(sample(field,key));
      else {
        const matches=look=>look?.[k]===value && look[fields[k]]===draft[fields[k]];
        if(!matches(looks[number-1]))number=looks.findIndex(matches)+1;
        addGarmentPicture(card,value,number||null,k);
      }
      const caption=document.createElement('span');
      caption.textContent=label;
      card.append(caption);
      card.onclick=()=>{
        if(guarded()||loading)return;
        if(!index&&slot!=='atelier')zoom(!zoomed());
        else show(k==='top'?avatarGroup(value):k,value,number||null);
      };
      board.append(card);
    }
    display.replaceChildren(board);
  }

  // Only the backdrop changes. Keep the owner's live model, outfit and
  // local face intact. Room purchases still use collection permissions.
  function previewRoom(key) {
    if(!sceneActor) {
      sceneActor=root.roomActor;
      if(slot==='scene') {
        modal.classList.add('wc-scenery');
        placeInventory();
        modal.removeAttribute('aria-labelledby');
        modal.setAttribute('aria-label',t('Сцени','Scenes'));
        rack.setAttribute('aria-label',t('Оберіть сцену','Choose a scene'));
        focusScene(false);
        fullScene.hidden=compare.hidden=false;
        save.before(buy);
        expand(false);
      }
      display.replaceChildren();
      sceneActor.mount(display);
      delete stage.dataset.detail;
      if(zoomed())sceneActor.zoom(true);
    }
    sceneActor.previewScene?.(key);
    stage.dataset.mode='room';
    if(!sceneMode())identify(t('Моя кімната','My room'));
    backdrop(key);
  }
  function backdrop(key) {
    if(locationArt?.dataset.scene===key)return;
    // Bound the number of full-screen layers during rapid keyboard navigation.
    for(const layer of modal.querySelectorAll('.wc-location'))if(layer!==locationArt)layer.remove();
    const next=sample('scene',key);
    next.className='wc-location room-art';
    modal.insertBefore(next,stage);
    const previous=locationArt;
    locationArt=next;
    if(previous) {
      if(reduced.matches)previous.remove();
      else {
        const fade=next.animate([{opacity:0},{opacity:1}],{duration:430,easing:'ease-out'});
        fade.onfinish=()=>previous.remove();
      }
    }
  }

  async function chooseModel(id,key,label) {
    if(roomView && root.roomActor?.draftModel===Number(key)) {
      display.classList.remove('wc-chooser');
      previewRoom(saved.scene);
      identify(t('Огляд · ','Preview · ')+label);
    } else {
      const image=new Image();
      image.alt=label;
      image.draggable=false;
      image.src=versioned('/static/portrait-'+key+'.webp');
      await image.decode();
      if(id!==token)return;
      // The current actor stays mounted until the replacement is ready.
      sceneActor?.unmount();sceneActor=null;
      modal.querySelectorAll('.wc-location').forEach(layer=>layer.remove());locationArt=null;
      stage.dataset.mode='choose';
      identify(t('Огляд · ','Preview · ')+label);
      display.classList.add('wc-chooser');
      display.replaceChildren(image);
    }
    create.href='/me?tab=studio&look='+key;
    create.setAttribute('aria-label',t('У 3D-студію · ','Open 3D studio · ')+label);
    shop.href='/shop';
  }

  async function displayOnly(id,key,label) {
    viewer?.stop();viewer=null;
    const img=new Image();
    img.alt=label;
    img.src=versioned('/static/item-'+key+'.png');
    display.replaceChildren(img);
    await loadAvatarChunks();
    if(id!==token)return;
    const target=document.createElement('canvas');
    target.setAttribute('aria-label',label);
    display.append(target);
    const product=models[key];
    const instance=await window.OrysaAvatar3D.mountItem3D(target,{...product,src:versioned(product.src)});
    if(id!==token){instance.stop();return;}
    viewer=instance;img.remove();
  }

  function mark(label) {
    pin.firstElementChild.textContent=label;
    pin.setAttribute('aria-label',t('Деталі · ','Details · ')+label);
    pin.hidden=!!(studio&&!studio.ready);
    if(pin.hidden&&zoomed())zoom(false);
    if(pin.hidden)return;
    if(zoomed())zoom(true);
  }
  const zoomed=()=>stage.classList.contains('zoom-piece');

  function fittingRoom() {
    if(!locationArt&&saved.scene&&(roomView||saved.scene!=='studio'))backdrop(saved.scene);
  }
  function releaseFit() {
    if(fitting){
      rotation=fitting.rotation;
      walk.hidden=true;
      locationArt?.remove();locationArt=null;
    }
    fitting?.dispose();
    fitting=layer=null;
    if(buy.parentElement!==person.parentElement)person.after(buy);
  }
  const fitEligible=()=>shelf?.active&&!unsupported&&fitApi&&isGarment();
  const previewConfig=()=>fitApi.tryOn(shelf.active,actor,layer,items);
  function previewPiece(label) {
    actor=fitting.actor;
    identifyPrivate();
    fitting.preview(previewConfig(),label,fittingSlot());
  }
  function changeActor() {
    if(guarded()||loading||!activeFit())return;
    notice('');
    previewPiece(choices[selected][1]);
    sync();
  }
  async function fitPiece(id,label) {
    const next=fitApi.selection(draft,isSet()?'looks':slot);
    if(Object.keys(next).length!==(isSet()?6:2))return false;
    if(!fitting) {
      const [api,renderer]=await Promise.all([
        import(versioned('/static/personal-closet.js')),
        import(versioned('/static/personal-viewer.js'))
      ]);
      if(id!==token)return false;
      fitting=api.personalCloset({modal,owner,shelf,notice,renderer,items,rotation,onActor,
        light:roomView?.light,walking,paused,fitting:{index:actor,change:changeActor}
      });
    }
    const ready=await fitting.ready;
    if(id!==token)return false;
    if(!ready) {
      unsupported=true;
      releaseFit();
      notice(t('Для цієї моделі доступний перегляд комплекту.','Outfit preview only for this model.'));
      return false;
    }
    stage.dataset.mode='personal';
    layer=next;
    fittingRoom();
    save.before(buy);
    previewPiece(label);
    if(walk.hidden)showWalk();
    return true;
  }

  async function select(index,fromTab=false) {
    if(guarded()||!choices[index])return;
    comparing=false;
    pending=index;
    const id=++token;
    const [key,label]=choices[index];
    notice('');
    loading=true;failed=false;pin.hidden=true;
    sync();
    try {
      if(slot==='choose') {
        await chooseModel(id,key,label);
      } else if(studio) {
        studioTone=index;
        studio.preview(index);
        identify(t('У профілі · ','On profile · ')+studioNames[studioModelId(studio.model)]);
        const look=Object.keys(studioRunwayCast).find(n=>studioRunwayCast[n]===studio.model);
        shop.href=look?'/shop/runway?look='+look:'/shop';
      } else if(slot==='models') {
        identify(t('3D-вітрина · лише огляд','3D display · view only'));
        shop.href='/marketplace?cat=items';
        await displayOnly(id,key,label);
      } else {
        const look=slot==='looks',coat=slot==='coats';
        if(look)shop.firstChild.nodeValue=t('На подіум','Runway');
        const field=coat?'top':slot;
        // Never carry a temporary 3D fitting into a public collection save.
        const live=fitEligible()&&!flat&&!editorial;
        if(live)draft={...saved};
        if(slot==='atelier')draft={...saved,...atelier[index].fit};
        else if(look)draft={...saved,...looks[Number(key)-1]};
        else {
          const color=fields[field];
          const source=variantLook&&looks[variantLook-1];
          variant=source?.[field]===key?variantLook:null;
          if(color&&(live||draft[field]!==key||variant||location.hash==='#piece='+key)&&colors[key])draft[color]=variant?source[color]:colors[key];
          draft[field]=key;
        }
        shop.href=slot==='atelier'?'/shop?collection=atelier&q='+encodeURIComponent(label):
          look?'/shop/runway?look='+key:'/shop?piece='+encodeURIComponent(key)+(variant?'&look='+variant:'');
        stage.dataset.mode=editorial?(coat?'coats':'looks'):'collection';
        if(editorial) {
          identify(coat?t('Фото колекції','Collection photo'):t('Модель подіуму','Runway model'));
          const image=new Image();
          image.src=versioned('/static/'+(coat?'sofia-'+index:'portrait-'+studioRunwayCast[key])+'.webp');
          image.alt=label;image.draggable=false;
          await image.decode();
          if(id!==token)return;
          if(coat)revealCoat(photos,image,index<selected,reduced.matches||index===selected);
          else {display.classList.add('wc-runway');display.replaceChildren(image);}
        } else if(live&&await fitPiece(id,label)) {
          // The local viewer positions its own pin on the chosen person.
        } else if(id!==token)return;
        else if(slot==='scene'&&root.roomActor) {
          previewRoom(key);
        } else {
          if(fitting)releaseFit();
          stage.dataset.mode='collection';
          identify(slot==='atelier'?'Andrii Atelier':slot==='scene'?t('Моя кімната','My room'):look||variant?'SS27 · '+lookNames[Number(look?key:variant)-1]:t('Мій комплект','My outfit'));
          layout(key);
        }
      }
      if(id!==token)return;
      if(!activeFit())mark(label);
      if(!activeFit()&&!fromTab&&!reduced.matches&&!editorial&&!sceneActor&&display.animate)
        display.animate([{opacity:.7},{opacity:1}],{duration:240});
    } catch {
      if(id!==token)return;
      failed=true;
      if(fitting)releaseFit();
      if(slot==='models'){
        display.querySelector('canvas')?.remove();
        if(display.querySelector('img')?.naturalWidth)mark(label);
      } else if(!studio) {
        display.replaceChildren();
        if(!editorial&&slot!=='choose')addGarmentPicture(display,key);
      }
      notice(t('Не вдалося показати образ. Торкніться речі ще раз.','Preview unavailable. Tap the item to retry.'));
    }
    if(id!==token)return;
    loading=false;selected=index;
    wear.hidden=!fitEligible()||failed;
    wear.setAttribute('aria-pressed',String(activeFit()));
    wear.textContent=activeFit()?t('До комплекту','View outfit'):t('Приміряти 3D','Try in 3D');
    person.hidden=!['coats','looks'].includes(slot);
    person.setAttribute('aria-pressed',String(editorial));
    person.textContent=editorial?t('До комплекту','Back to outfit'):
      slot==='coats'?t('Фото колекції','Collection photo'):t('Фото образу','Runway photo');
    shop.setAttribute('aria-label',label+t(' · Магазин',' · Shop'));
    sync();
  }

  function switchView(photo,layoutOnly) {
    if(guarded()||loading)return;
    zoom(false);
    releaseFit();
    editorial=photo;
    flat=layoutOnly;
    if(slot!=='coats'&&!isSet())draft=outfit;
    viewer?.stop();viewer=null;
    display.className='wc-display';
    display.replaceChildren();photos.replaceChildren();
    select(selected);
  }
  person.onclick=()=>switchView(!editorial,true);
  wear.onclick=()=>{
    if(!personal)return switchView(false,activeFit());
    if(guarded()||wear.hidden)return;
    actor=personal.actor;
    const key=shelf.active[actor?'partnerFit':'fit']?.top;
    show(avatarGroup(key));
    expand(true);
  };

  const seen={};
  function show(next,key,look=null) {
    if(guarded())return;
    if(choices?.[selected])seen[slot]=choices[selected][0];
    if(personal)actor=personal.actor;
    // A tab change only changes the clothes. Keep the decoded pair, its
    // camera angle and its WebGL contexts when switching garment slots.
    const garment=['top','coats','bottoms','shoes','looks','atelier'].includes(next);
    const reuse=garment&&fitApi&&personal?.toFitting(changeActor);
    if(reuse){fitting=personal;personal=null;}
    stop(reuse||activeFit()&&garment);
    notice('');
    selected=-1;pending=0;choices=null;
    editorial=false;variantLook=look;variant=null;
    loading=failed=false;
    slot=next;
    const sequence=[...tabsByKey.keys()];
    const direction=sequence.indexOf(next)<sequence.indexOf(rack.dataset.mode)?-1:1;
    stage.dataset.mode=rack.dataset.mode=slot;
    rack.replaceChildren();
    for(const [k,b] of tabsByKey)b.setAttribute('aria-pressed',String(k===slot));
    if(!tabs.hidden)tabsByKey.get(slot)?.scrollIntoView({block:'nearest',inline:'nearest'});
    if(slot==='personal') {
      flat=false;
      identifyPrivate();
      modal.setAttribute('aria-busy','true');
      save.disabled=true;
      const id=token;
      Promise.all([
        import(versioned('/static/personal-closet.js')),
        import(versioned('/static/personal-viewer.js'))
      ]).then(([module,renderer])=>{
        if(id!==token)return;
        fittingRoom();
        personal=module.personalCloset({modal,owner,shelf,items,notice,renderer,rotation,onActor,
          light:roomView?.light,walking,paused,personIndex:actor,saved:config=>{
          shelf.active=config;
          root.dispatchEvent(new CustomEvent('personal-saved',{detail:config}));
        }});
        return personal.ready.then(ready=>{if(ready&&id===token)showWalk();});
      }).catch(()=>{
        if(id===token)notice(t('Відкрийте «Мої 3D» у студії, щоб перевірити модель.','Open My 3D in the studio to check your model.'));
      }).finally(()=>{if(id===token)modal.removeAttribute('aria-busy');});
      return;
    }
    // Only owned edits travel between tabs. An unpaid preview belongs
    // exclusively to the visible piece. A runway set is self-contained.
    for(const [field,value,,owned] of items) {
      if(!owned&&outfit[field]===value) {
        outfit[field]=saved[field];
        if(fields[field])outfit[fields[field]]=saved[fields[field]];
      }
    }
    // Changing a location must never commit a pending clothing preview.
    draft=['looks','atelier','coats','scene'].includes(next)?{...saved}:outfit;

    if(slot==='choose') {
      choices=cast;
      key=seen.choose??String(studioModelId(starter.model));
    } else if(slot==='portrait') {
      studio=root.studioWardrobe;
      studio.mount(display);
      if(roomView)fittingRoom();
      choices=studio.tones.map((name,i)=>[String(i),name]);
      key=String(studio.tone);
    } else if(slot==='models') {
      choices=[['jacket',t('Куртка','Jacket')],['sneakers',t('Кросівки','Sneakers')],['dress',t('Сукня','Dress')]];
      // Retire the old display-only figures without removing owned items.
      for(const [key,product] of Object.entries(models))
        if(product.textured&&!key.startsWith('person-'))choices.push([key,product.label||key]);
    } else if(slot==='atelier') {
      choices=atelier.map(({name,uk:local,fit})=>[name,t(local,name),
        Object.keys(fields).every(k=>items.some(([f,v,,owned])=>f===k&&v===fit[k]&&owned))]);
      key=seen.atelier;
    } else if(slot==='looks') {
      choices=looks.flatMap((_,i)=>studioRunwayCast[i+1]?[[String(i+1),lookNames[i]]]:[]);
      if(!choices.some(([id])=>id===key))key=choices[0][0];
    } else if(slot==='coats')choices=coats;
    else choices=items.filter(([field,value])=>field===slot&&coatIndex(value)<0).map(row=>[row[1],nameOf(row),row[3]]);
    if(key==null&&fitEligible()&&!isSet()) {
      const worn=shelf.active[actor?'partnerFit':'fit'];
      const field=fittingSlot();
      if(worn&&choices.some(([value])=>value===worn[field])) {
        key=worn[field];
        variantLook=looks.findIndex(row=>row[field]===key&&row[fields[field]]===worn[fields[field]])+1||null;
      }
    }
    key??=slot==='looks'||slot==='models'?seen[slot]:slot==='coats'?(seen.coats??draft.top):draft[slot];
    choices.forEach(([value,label,owned],i)=>{
      const b=document.createElement('button');
      if(slot==='choose')b.dataset.model=value;
      else b.dataset.piece=value;
      b.setAttribute('aria-label',label);
      b.title=label;
      if(studio) {
        const swatch=document.createElement('i');
        swatch.style.backgroundColor=studio.palette[i];
        b.append(swatch);
      } else if(['choose','looks','models'].includes(slot)) {
        const img=new Image();
        const number=slot==='looks'?studioRunwayCast[value]:value;
        img.src=versioned(slot==='models'?'/static/item-'+value+'.png':'/static/portrait-'+number+'.webp');
        img.alt='';
        b.append(img);
      } else if(slot==='atelier') {
        addGarmentPicture(b,atelier[i].fit.top,null,'top');
      } else if(['accessory','hair_style','scene'].includes(slot)) {
        b.append(sample(slot,value));
      } else {
        const lookId=looks[variantLook-1]?.[slot]===value?variantLook:null;
        addGarmentPicture(b,value,lookId,slot);
      }
      if(slot==='scene') {
        if(!owned)b.dataset.locked='';
        sceneStatus(b,owned);
      }
      if(slot!=='coats') {
        const caption=document.createElement('span');
        caption.className='wc-caption';
        caption.textContent=(slot!=='scene'&&owned===false?'◇ ':'')+label;
        b.append(caption);
      }
      b.onclick=()=>{
        if(selected!==i||loading||failed||comparing)select(i);
        if(sceneMode())b.scrollIntoView({behavior:reduced.matches?'instant':'smooth',block:'nearest',inline:'nearest'});
      };
      rack.append(b);
    });
    const at=Math.max(0,choices.findIndex(([value])=>value===key));
    rack.children[at]?.scrollIntoView({block:'nearest',inline:'center'});
    // Reveal only visible thumbnails, never translate the scroll rail or its buttons.
    const bounds=rack.getBoundingClientRect();
    let delay=0;
    for(const button of rack.children){
      const rect=button.getBoundingClientRect();
      if(rect.right<=bounds.left||rect.left>=bounds.right)continue;
      const image=button.querySelector('img,.garment-photo,.wc-scene,.wc-caption');
      window.orysaMotion?.cue(image,[{opacity:.35,translate:(direction*11)+'px 0'},{opacity:1,translate:'0 0'}],"garment",delay);
      delay=Math.min(100,delay+23);
    }
    select(at,true);
  }

  function addTab(key,label) {
    const button=document.createElement('button');
    button.dataset.slot=key;
    button.textContent=label;
    button.onclick=()=>{if(slot!==key)show(key);};
    tabsByKey.set(key,button);
    tabs.append(button);
  }
  addTab('personal',t('Мої 3D','My 3D'));
  addTab('choose',t('3D-моделі','3D models'));
  addTab('portrait',t('Мій образ','My look'));
  if(atelier.length)addTab('atelier','Andrii Atelier');
  for(const [k,v] of Object.entries({...slots,looks:t('Подіум','Runway'),models:t('3D-вітрина','3D display')}))addTab(k,v);
  if(inventory.daily){
    const prizes=document.createElement('button');
    prizes.type='button';prizes.className='wc-prizes';
    prizes.textContent=t('Призи за ігри','Game rewards');
    prizes.hidden=!root.showGameAwards;
    root.addEventListener('journey-ready',()=>{prizes.hidden=false;});
    prizes.onclick=()=>{if(!guarded())root.showGameAwards?.();};
    tabs.append(prizes);
  }
  function refreshTabs() {
    tabsByKey.get('personal').hidden=!shelf?.active;
    tabsByKey.get('portrait').hidden=!root.studioWardrobe||!!shelf?.active;
    tabsByKey.get('choose').hidden=!!(shelf?.active||root.studioWardrobe);
    if(studio){
      sync();
      pin.hidden=!studio.ready;
    }
  }
  root.addEventListener('studio-wardrobe-ready',()=>{
    if(modal.open&&roomView)root.roomActor?.restoreFraming(roomView);
    refreshTabs();
    if(modal.open&&slot==='scene'&&root.roomActor&&!sceneActor&&choices?.[selected]){
      previewRoom(choices[selected][0]);
      sync();
    }
    if(modal.open&&!sections.disabled&&slot==='choose'&&root.studioWardrobe&&!shelf?.active)show('portrait');
  });

  // Only buy the selected piece, or the missing pieces of this specific set.
  // A user can inspect locked pieces without a charge or a profile write.
  let payment;
  buy.onclick=async()=>{
    if(guarded()||loading||failed||buy.hidden||!canPurchase)return;
    const {need,total}=price();
    if(!need.length||!total)return;
    const key=choices[selected]?.[0];
    if(slot==='looks'?!need.every(([field,value])=>looks[Number(key)-1]?.[field]===value):
       (need.length!==1||need[0][1]!==key))return;
    // A missions shortcut only navigates. Keep the selected piece, dye and
    // camera for the return trip, without entering the payment flow.
    if(total>wallet) {
      location.assign('/missions'+rememberTrip());
      return;
    }
    const list=need.map(nameOf).join(', ');
    busy=true;sync();
    try {
      const action=activeFit()?t('Додати до гардероба. Щоб вдягнути річ після покупки, натисніть «Одягнути»','Add to wardrobe. Choose Wear after purchase to apply'):
        slot==='scene'?t('Додати сцену до гардероба','Add scene to wardrobe'):
        t('Одяг 3D-моделі не зміниться. Додати до колекції','Your 3D outfit stays the same. Add to collection');
      const prompt=action+' · '+list+
        (need.length===3?t(' зі знижкою 10%',' at 10% off'):'')+'? '+wallet+' − '+total+' = '+(wallet-total)+' OC';
      const offer=slot==='scene'?t(
        '«'+list+'» · '+total+' OC за кімнату. Разова покупка за тестові монети. Залишиться '+(wallet-total)+' OC. Щоб змінити кімнату після покупки, натисни «Зберегти».',
        list+' · '+total+' OC for this room. One-time purchase with test coins. Remaining balance: '+(wallet-total)+' OC. Choose Save after purchase to change your room.'
      ):prompt;
      if(!await confirmSheet(offer,t('Купити за ','Buy for ')+total+' OC')||!modal.open)return;
      const keys=need.map(row=>row[1]);
      const body=slot==='looks'?{items:keys,total}:{field:need[0][0],value:keys[0],total};
      const url=slot==='looks'?'/shop/checkout':'/shop/buy';
      const signature=JSON.stringify([url,body]);
      if(payment?.signature!==signature)payment={signature,idem:crypto.randomUUID?.()||Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')};
      const result=await postJson(url,{...body,idem:payment.idem});
      if(!result.ok||!Number.isSafeInteger(result.balance)||result.owned&&!keys.every(k=>result.owned.includes(k)))throw Error();
      payment=null;
      wallet=result.balance;
      for(const row of need)row[3]=true;
      publishInventory();
      root.dispatchEvent(new CustomEvent('wardrobe-purchase',{detail:items}));
      for(const b of rack.children)if(keys.includes(b.dataset.piece)) {
        const caption=b.querySelector('.wc-caption');
        delete b.dataset.locked;
        if(caption)caption.textContent=b.title;
        if(slot==='scene')sceneStatus(b,true);
      }
      if(slot==='scene')notice(t('У колекції. Натисни «Зберегти», щоб змінити кімнату.',
        'Added to collection. Choose Save to change your room.'));
      else if(activeFit())notice(t('У гардеробі · ','Added · ')+wallet+' OC');
      else notice(t('У гардеробі · Залишок ','Added · Balance ')+wallet+' OC');
    } catch(e) {
      notice(e.rejected?e.message:t('Оновіть сторінку, щоб перевірити покупку.','Refresh to check your purchase.'));
    } finally {busy=false;sync();}
  };

  save.onclick=async()=>{
    if(guarded()||save.disabled||save.hidden)return;
    if(personal)return personal.save();
    busy=true;sync();
    try {
      if(activeFit()) {
        // Preview is free. Only inventory confirmed by the server may
        // be pinned on this device, in a compare-and-swap transaction.
        if(locked().length||Object.keys(fitApi.cleanFit(layer,items)).length!==Object.keys(layer).length)
          throw Error();
        const next=previewConfig();
        const synced=await store.setActive(owner,next,shelf.active);
        shelf.active=next;
        root.dispatchEvent(new CustomEvent('personal-saved',{detail:next}));
        notice(synced?t('Одягнено · синхронізовано','Wearing · synced'):t('Одягнено · лише в цьому браузері','Wearing · in this browser only'));
      } else if(studio) {
        await studio.save(studioTone);
        notice(t('Колір збережено','Colour saved'));
      } else {
        const data=await postJson('/avatar/save',{avatar:draft,previous:saved});
        if(!data.ok||!data.avatar)throw Error();
        saved=data.avatar;draft=outfit={...saved};
        publishInventory();
        const roomStage=root.querySelector('.world-room');
        if(slot==='scene')delete roomStage.dataset.preview;
        roomStage.dataset.scene=saved.scene;
        notice(slot==='scene'?t('Сцену збережено','Scene saved'):t('Комплект збережено','Outfit saved'));
      }
    } catch(e) {
      notice(e.status===409||e.code==='stale'||e.code==='missing'?t('Образ змінився в іншій вкладці. Оновіть сторінку.','Your look changed in another tab. Reload the page.'):
        e.rejected?e.message:t('Не вдалося зберегти. Спробуйте ще.','Could not save. Try again.'));
    } finally {busy=false;sync();}
  };
  function step(by) {
    if(guarded())return;
    if(personal)return personal.step(by);
    if(!choices?.length)return;
    const at=(pending+by+choices.length)%choices.length;
    rack.children[at].scrollIntoView({block:'nearest',inline:'nearest'});
    select(at);
  }
  let pointer,lastWheel=0;
  stage.onpointerdown=e=>{
    if(!editorial||slot!=='coats'||e.target.closest('button')||!e.isPrimary||e.button!==0)return;
    pointer=[e.clientX,e.clientY];
    stage.setPointerCapture(e.pointerId);
  };
  stage.onpointercancel=()=>pointer=null;
  stage.onpointerup=e=>{
    if(!pointer)return;
    const x=e.clientX-pointer[0],y=e.clientY-pointer[1];
    pointer=null;
    if(Math.abs(x)>Math.max(35,Math.abs(y)))step(x<0?1:-1);
  };
  stage.addEventListener('wheel',e=>{
    if(e.ctrlKey||!editorial||Math.abs(e.deltaY)<10||performance.now()-lastWheel<600)return;
    lastWheel=performance.now();step(Math.sign(e.deltaY));
  },{passive:true});
  modal.onkeydown=e=>{
    if(modal.classList.contains('wc-clear'))return;
    if(e.altKey||e.metaKey||e.ctrlKey||guarded()||e.target.closest('[role=slider]'))return;
    const at=personal?.index??pending;
    const delta={ArrowLeft:-1,ArrowRight:1,Home:-at,End:rack.children.length-1-at}[e.key];
    if(!Number.isInteger(delta))return;
    e.preventDefault();step(delta);rack.children[personal?.index??pending]?.focus({preventScroll:true});
  };

  const pattern=/^#(?:wardrobe|piece=([a-z0-9_]{1,48})(?:&runway=([1-6]))?|outfit=([1-6]))$/;
  function rememberTrip() {
    const key=choices?.[selected]?.[0];
    let hash='#wardrobe';
    if(slot==='atelier')hash='#wardrobe';
    else if(slot==='looks'&&key)hash='#outfit='+key;
    else if(key&&(isGarment()||['accessory','hair_style','scene'].includes(slot)))
      hash='#piece='+key+(variant?'&runway='+variant:'');
    if(!pattern.test(hash))return '#wardrobe';
    if(shelf?.active)session?.remember(owner,shelf.active,actor,{back,walk:walking,hash,room:roomView,
      rotation:(personal||fitting)?.rotation??rotation});
    // Back should also open the last piece if the user browsed several tabs.
    if(hash!==location.hash) {
      const state={...history.state};
      if(state.loftStep?.hash===location.hash)state.loftStep={...state.loftStep,hash};
      history.replaceState(state,'',hash);
    }
    return hash;
  }
  shop.addEventListener('click',event=>{
    if(!shelf?.active||shop.hidden||event.defaultPrevented||
       event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||event.button)return;
    rememberTrip();
  });
  let returnControl;
  async function route(event) {
    let match=pattern.exec(location.hash);
    if(!match) {
      visit++;
      if(modal.open) {
        stop();modal.close();
        const homeIcon=(location.hash==='#world-room'?open:root.querySelector('.loft-actions a[href="#world-room"]'))?.querySelector('svg');
        window.orysaMotion?.cue(homeIcon,[{scale:'.78'},{scale:'1.11',offset:.55},{scale:'1'}],"emblem");
        const target=returnControl;
        returnControl=null;
        if(target) {
          const hash=location.hash;
          const destination=hash==='#world-room'?target:root.querySelector('.loft-actions a[href="#world-room"]');
          requestAnimationFrame(()=>{
            if(!modal.open && location.hash===hash && destination?.isConnected)destination.focus({preventScroll:true});
          });
        }
      }
      return;
    }
    if(guarded())return;
    const id=++visit;
    if(!modal.open) {
      const step=history.state?.loftStep;
      back=step?.hash===location.hash?step.from:event?.oldURL?new URL(event.oldURL).hash:'';
      if(pattern.test(back))back='';
      if(back==='#world-room')returnControl=match[1]?root.querySelector('[data-guide="scene"]'):open;
      modal.showModal();
      window.orysaMotion?.cue(tray,[{opacity:.32},{opacity:1}],"reveal");
      window.orysaMotion?.cue(modal.querySelector('.wc-close svg'),[{rotate:'-38deg',opacity:.3},{rotate:'0deg',opacity:1}],"tab");
    }
    stop();notice('');
    // Other controls must not open an old slot while the owner is resolved.
    sections.disabled=true;
    save.hidden=shop.hidden=true;
    save.disabled=true;choices=null;
    tabs.hidden=true;rack.replaceChildren();
    identify(t('Гардероб','Wardrobe'));
    let collection;
    if(owner) {
      try {
        let deadline;
        try {
          collection=await Promise.race([
            import('./personal-account.js?v=3').then(store=>store.listAvatars(owner)),
            new Promise(resolve=>{deadline=setTimeout(resolve,5000);})
          ]);
        } finally {clearTimeout(deadline);}
      } catch { /* Studio and collection remain usable without IndexedDB. */ }
    }
    // A direct wardrobe link may arrive before the profile has mounted.
    if(!match[1]&&!match[3]&&!collection?.active&&root.dataset.portrait&&!root.studioWardrobe) {
      await new Promise(resolve=>{
        const finish=()=>{
          clearTimeout(deadline);
          root.removeEventListener('studio-wardrobe-ready',finish);
          resolve();
        };
        const deadline=setTimeout(finish,5200);
        root.addEventListener('studio-wardrobe-ready',finish);
      });
    }
    if(id!==visit||!modal.open)return;
    shelf=collection;
    actor=0;unsupported=flat=false;rotation=roomView=undefined;walking=false;
    delete modal.dataset.roomLight;
    // A catalogue actor borrows the same lighting as a device-only actor.
    if(!shelf?.active && back==='#world-room') {
      roomView=root.roomActor?.framing();
      if(roomView) {
        modal.dataset.roomLight=roomView.light;
        if(root.roomActor.draftModel)seen.choose=String(root.roomActor.draftModel);
      }
    }
    if(shelf?.active) {
      let nav;
      try {
        [store,fitApi,nav]=await Promise.all([import('./personal-account.js?v=3'),import('./personal-fit.js?v=1'),
          import(versioned('/static/personal-session.js')).catch(()=>null)]);
      } catch {unsupported=true;}
      if(id!==visit||!modal.open)return;
      session=nav;
      const context=session?.resume(owner,shelf.active,!event)||{};
      actor=context.actor??0;
      rotation=context.rotation;
      paused=!!root.roomActor?.isPaused?.(shelf.active.id);
      walking=context.walk??(!paused&&shelf.active.motion===1);
      if(context.back)back=context.back;
      if(back==='#world-room') {
        roomView=context.room??root.roomActor?.framing();
        if(roomView) {
          rotation??=roomView.angle*Math.PI/180;
          modal.dataset.roomLight=roomView.light;
          root.roomActor?.restoreFraming(roomView);
        }
      }
      if(context.hash&&location.hash==='#wardrobe')match=pattern.exec(context.hash);
    }
    sections.disabled=false;
    refreshTabs();
    outfit={...saved};
    const [,key,fromLook,whole]=match;
    const item=items.find(row=>row[1]===key);
    if(whole)show('looks',whole);
    else if(item)show(item[0]==='top'?avatarGroup(key):item[0],key,Number(fromLook)||null);
    else if(key==='dress')show('models',key);
    else if(shelf?.active)show('personal');
    else if(root.studioWardrobe)show('portrait');
    else show('choose');
    if(key&&!item&&key!=='dress')notice(t('Річ недоступна','Item unavailable'));
    expand(!sceneMode()&&!['personal','portrait','coats','choose'].includes(slot));
    // Keep keyboard navigation anchored to the item from the shop or bookmark.
    if (key && item) {
      const linked = Array.from(rack.children).find(b => b.dataset.piece === key);
      linked?.focus({preventScroll:true});
    }
  }
  function close(hash) {
    if(guarded())return;
    if(modal.classList.contains('wc-clear')){focusScene(false);fullScene.focus();return;}
    if(zoomed()){zoom(false);return;}
    root.closeLoftPanel(hash);
  }
  modal.oncancel=event=>{event.preventDefault();close(back);};
  $('.wc-close').onclick=()=>{zoom(false);close(back);};
  $('.wc-logo').onclick=$('.wc-dock button').onclick=()=>{zoom(false);close('');};
  window.addEventListener('hashchange',route);
  window.addEventListener('pagehide',e=>{if(!e.persisted){visit++;stop();}});
  route();
})();
