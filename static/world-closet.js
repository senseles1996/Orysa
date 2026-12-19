// This layer belongs to the profile. Both the room and the editor keep
// their own camera and unsaved state while the wardrobe is open.
(() => {
  const root = document.querySelector('#world-room[data-collection]');
  if (!root) return;
  const {items, looks, models, handle, colors, prices, lookNames, canPurchase, balance, outfit:initial} = JSON.parse(root.dataset.collection);
  const uk = document.documentElement.lang === 'uk';
  const t = (ua,en) => uk ? ua : en;
  const title = t('Гардероб','Wardrobe');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const coats = studioCoats.map(([key,ua,en]) => [key,t(ua,en)]);
  const slots = {top:t('Верх','Tops'), coats:t('Куртки','Jackets'), bottoms:t('Низ','Bottoms'),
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
      <button class="wc-logo"><img src="/static/orbit.svg" alt=""><span></span></button>
      <button class="wc-inventory wc-glass" aria-expanded="false" aria-controls="wc-tabs"
        aria-label="${t('Мої речі','My items')}">${icon('hanger')}</button>
      <button class="wc-close wc-glass" autofocus aria-label="${t('Закрити','Close')}">${icon('close')}</button>
    </div>
    <div class="wc-bottom">
      <div class="wc-buttons">
        <a class="wc-mine wc-glass" href="/model#mine" hidden>${t('Мої 3D','My 3D')}${icon('next')}</a>
        <button class="wc-person wc-glass" hidden aria-pressed="false"></button>
        <button class="wc-buy wc-glass" hidden></button>
      </div>
      <div class="wc-message" role="status"></div>
      <div class="wc-tray wc-glass">
        <div class="wc-actions">
          <h2 id="closet-heading"><button class="wc-sections" aria-expanded="false" aria-controls="wc-tabs">${title}${icon('next')}</button></h2>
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
  const person = $('.wc-person');
  const buy=$('.wc-buy'), account=$('.wc-logo span'), sections=$('.wc-sections');
  const owner=root.dataset.scan;
  const create=$('.wc-create'),mine=$('.wc-mine');
  const cast=studioRoster.map(id=>[String(id),studioNames[id]]);
  const starter=JSON.parse(root.dataset.studio);
  const fields={top:'top_color',bottoms:'bottom_color',shoes:'shoe_color'};
  const coatIndex=key=>coats.findIndex(([v])=>key===v);
  const avatarGroup=key=>coatIndex(key)>=0?'coats':'top';
  let saved=initial;
  let wallet=balance, draft, outfit, slot, choices, pending, selected, variant, variantLook, studioTone;
  let busy=false, loading=false, failed=false, editorial=false, back='', timer;
  let token=0, visit=0, viewer, personal, shelf, studio;
  const tabsByKey=new Map();
  const locked=()=>items.filter(([field,key,,owned])=>!owned&&draft[field]===key);
  const guarded=()=>busy||personal?.busy;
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
  function stop() {
    token++;
    personal?.dispose();personal=null;
    studio?.unmount();studio=null;
    viewer?.stop();viewer=null;
    display.replaceChildren();
    display.className='wc-display';
    photos.replaceChildren();
    pin.style.removeProperty('top');pin.style.removeProperty('left');
    stage.classList.remove('zoom-piece');
    pin.setAttribute('aria-pressed','false');
    pin.hidden=person.hidden=buy.hidden=create.hidden=mine.hidden=true;
    create.removeAttribute('href');
    shop.removeAttribute('aria-label');
    save.hidden=false;
    shop.hidden=false;
    shop.firstChild.nodeValue=t('У магазин','Shop');
    modal.removeAttribute('aria-busy');
    delete stage.dataset.zone;
  }
  function zoom(active) {
    if(personal)return personal.zoom(active);
    stage.classList.toggle('zoom-piece',active);
    pin.setAttribute('aria-pressed',String(active));
    if(studio)studio.zoom(active);

  }
  function expand(active) {
    tabs.hidden=!active;
    for(const b of [sections,$('.wc-inventory')])b.setAttribute('aria-expanded',String(active));
    if(active)tabs.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  sections.onclick=$('.wc-inventory').onclick=()=>expand(tabs.hidden);
  pin.onclick=()=>zoom(!stage.classList.contains('zoom-piece'));
  function price() {
    const need=locked();
    const amount=need.reduce((n,row)=>n+(prices[row[1]]||0),0);
    return {need,total:slot==='looks'&&need.length===3 ? amount-Math.floor(amount/10):amount};
  }
  function sync() {
    if(personal)return;
    const preview=slot==='models'||slot==='choose'||editorial;
    const unavailable=studio&&!studio.ready&&!studio.failed;
    const blocked=failed||studio?.failed;
    const unchanged=studio?studioTone===studio.tone:Object.keys(saved).every(k=>draft[k]===saved[k]);
    const {need,total}=studio||preview?{need:[],total:0}:price();
    const waiting=busy||loading||unavailable;
    save.hidden=preview;
    save.disabled=!!(waiting||blocked||need.length||unchanged||studio&&!studio.canSave);
    save.textContent=busy?t('Зачекайте','Wait'):blocked?t('Недоступно','Unavailable'):
      waiting?'…':need.length?t('Закрито','Locked'):unchanged?t('Збережено','Saved'):t('Зберегти','Save');
    create.hidden=slot!=='choose'||waiting||failed;
    mine.hidden=!owner||slot!=='choose';
    buy.hidden=!!(waiting||failed||!need.length||!total||!canPurchase);
    buy.textContent=total>wallet?t('Бракує ','Need ')+(total-wallet)+' OC':
      t('Купити','Buy')+(need.length>1?' × '+need.length:'')+' · '+total+' OC';
    person.disabled=busy||loading;
    for(const [i,b] of Array.from(rack.children).entries()){
      b.setAttribute('aria-pressed',String(i===selected));
      b.disabled=!!(busy||studio?.failed);
    }
    modal.setAttribute('aria-busy',String(!!waiting));
  }

  // Inventory pieces do not share a rig with studio scans or imported GLBs.
  // Keep the set editable as individual cutouts. Never instantiate a second
  // character or write a garment selection to a portrait or private record.
  function layout(key) {
    const board=document.createElement('div');
    board.className='wc-layout';
    board.dataset.config=JSON.stringify(draft);
    const field=slot==='looks'||slot==='coats'?'top':slot;
    const main=field in fields?field:'top';
    const order=[main,...Object.keys(fields).filter(k=>k!==main)];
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
      const matches=look=>look?.[k]===value && look[fields[k]]===draft[fields[k]];
      let number=slot==='looks'?Number(key):variant;
      if(!matches(looks[number-1]))number=looks.findIndex(matches)+1;
      addGarmentPicture(card,value,number||null,k);
      const caption=document.createElement('span');
      caption.textContent=label;
      card.append(caption);
      card.onclick=()=>{
        if(guarded()||loading)return;
        if(!index&&field===main)zoom(!zoomed());
        else show(k==='top'?avatarGroup(value):k,value,number||null);
      };
      board.append(card);
    }
    if(!(field in fields)) {
      const detail=document.createElement('span');
      detail.className='wc-detail wc-glass';
      detail.dataset.item=key;
      detail.textContent=slots[field]+' · '+choices[pending][1];
      board.append(detail);
    }
    display.replaceChildren(board);
  }

  async function chooseModel(id,key,label) {
    identify(t('Вибір 3D-моделі','Choose a 3D model'));
    const image=new Image();
    image.alt=label;
    image.draggable=false;
    image.src=versioned('/static/runway-'+key+'.webp');
    display.classList.add('wc-chooser');
    await image.decode();
    if(id!==token)return;
    display.replaceChildren(image);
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

  function mark(key,label) {
    pin.firstElementChild.textContent=label;
    pin.setAttribute('aria-label',t('Деталі · ','Details · ')+label);
    stage.dataset.zone=slot==='choose'?'face':slot;
    pin.hidden=!!(studio&&!studio.ready)||slot==='models'||['hair_style','accessory','scene'].includes(slot)||(editorial&&slot==='looks');
    if(pin.hidden&&zoomed())zoom(false);
    if(stage.dataset.mode==='coats'||pin.hidden)return;
    if(zoomed())zoom(true);
  }
  const zoomed=()=>stage.classList.contains('zoom-piece');

  async function select(index,fromTab=false) {
    if(guarded()||!choices[index])return;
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
        identify(t('Мій 3D-образ','My 3D look'));
        shop.href=studio.model<=6?'/shop/runway?look='+studio.model:'/shop';
      } else if(slot==='models') {
        identify(t('3D-вітрина · лише огляд','3D display · view only'));
        shop.href='/marketplace?cat=items';
        await displayOnly(id,key,label);
      } else {
        const look=slot==='looks',coat=slot==='coats';
        if(look)shop.firstChild.nodeValue=t('На подіум','Runway');
        const field=coat?'top':slot;
        if(look)draft={...saved,...looks[Number(key)-1]};
        else {
          const color=fields[field];
          const source=variantLook&&looks[variantLook-1];
          variant=source?.[field]===key?variantLook:null;
          if(color&&(draft[field]!==key||variant||location.hash==='#piece='+key)&&colors[key])draft[color]=variant?source[color]:colors[key];
          draft[field]=key;
        }
        shop.href=look?'/shop/runway?look='+key:'/shop?piece='+encodeURIComponent(key)+(variant?'&look='+variant:'');
        stage.dataset.mode=editorial?(coat?'coats':'looks'):'collection';
        if(editorial) {
          identify(coat?t('Фото на Софії','Sofia · campaign'):t('Модель подіуму','Runway model'));
          const image=new Image();
          image.src=versioned('/static/'+(coat?'sofia-'+index:'runway-'+key)+'.webp');
          image.alt=label;image.draggable=false;
          await image.decode();
          if(id!==token)return;
          if(coat)revealCoat(photos,image,index<selected,reduced.matches||index===selected);
          else {display.classList.add('wc-runway');display.replaceChildren(image);}
        } else {
          identify(look||variant?'SS27 · '+lookNames[Number(look?key:variant)-1]:t('Мій комплект','My outfit'));
          layout(key);
        }
      }
      if(id!==token)return;
      mark(key,label);
      if(!fromTab&&!reduced.matches&&!editorial&&display.animate)
        display.animate([{opacity:.7},{opacity:1}],{duration:240});
    } catch {
      if(id!==token)return;
      failed=true;
      if(!studio&&slot!=='models') {
        display.replaceChildren();
        if(!editorial&&slot!=='choose')addGarmentPicture(display,key);
      }
      notice(t('Не вдалося показати образ. Торкніться речі ще раз.','Preview unavailable. Tap the item to retry.'));
    }
    if(id!==token)return;
    loading=false;selected=index;
    person.hidden=!['coats','looks'].includes(slot);
    person.setAttribute('aria-pressed',String(editorial));
    person.textContent=editorial?t('До комплекту','Back to outfit'):
      slot==='coats'?t('Фото на Софії','Photo on Sofia'):t('Фото образу','Runway photo');
    shop.setAttribute('aria-label',label+t(' · Магазин',' · Shop'));
    sync();
  }

  person.onclick=()=>{
    if(guarded()||loading)return;
    zoom(false);
    editorial=!editorial;
    viewer?.stop();viewer=null;
    display.className='wc-display';
    display.replaceChildren();photos.replaceChildren();
    select(selected);
  };

  const seen={};
  function show(next,key,look=null) {
    if(guarded())return;
    if(choices?.[selected])seen[slot]=choices[selected][0];
    stop();
    notice('');
    selected=-1;pending=0;choices=null;
    editorial=false;variantLook=look;variant=null;
    loading=failed=false;
    slot=next;
    stage.dataset.mode=rack.dataset.mode=slot;
    rack.replaceChildren();
    for(const [k,b] of tabsByKey)b.setAttribute('aria-pressed',String(k===slot));
    if(slot==='personal') {
      identify(t('Мої 3D · лише я','My 3D · only me'));
      modal.setAttribute('aria-busy','true');
      save.disabled=true;
      const id=token;
      import(versioned('/static/personal-closet.js')).then(module=>{
        if(id!==token)return;
        personal=module.personalCloset({modal,owner,shelf,notice,saved:config=>{
          shelf.active=config;
          root.dispatchEvent(new CustomEvent('personal-saved',{detail:config}));
        }});
        return personal.ready;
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
    draft=next==='looks'||next==='coats'?{...saved}:outfit;

    if(slot==='choose') {
      choices=cast;
      key=seen.choose??String(starter.model);
    } else if(slot==='portrait') {
      studio=root.studioWardrobe;
      studio.mount(display);
      choices=studio.tones.map((name,i)=>[String(i),name]);
      key=String(studio.tone);
    } else if(slot==='models') {
      choices=[['jacket',t('Куртка','Jacket')],['sneakers',t('Кросівки','Sneakers')],['dress',t('Сукня','Dress')]];
    } else if(slot==='looks') {
      choices=looks.map((_,i)=>[String(i+1),lookNames[i]]);
    } else if(slot==='coats')choices=coats;
    else choices=items.filter(([field,value])=>field===slot&&coatIndex(value)<0).map(row=>[row[1],nameOf(row),row[3]]);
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
        img.src=versioned(slot==='models'?'/static/item-'+value+'.png':'/static/runway-'+value+'.webp');
        img.alt='';
        b.append(img);
      } else {
        const lookId=looks[variantLook-1]?.[slot]===value?variantLook:null;
        addGarmentPicture(b,value,lookId,slot);
      }
      if(slot!=='coats') {
        const caption=document.createElement('span');
        caption.className='wc-caption';
        caption.textContent=(owned===false?'◇ ':'')+label;
        b.append(caption);
      }
      b.onclick=()=>{if(selected!==i||loading||failed)select(i);};
      rack.append(b);
    });
    const at=Math.max(0,choices.findIndex(([value])=>value===key));
    rack.children[at]?.scrollIntoView({block:'nearest',inline:'center'});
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
  for(const [k,v] of Object.entries({...slots,looks:t('Подіум','Runway'),models:t('3D-вітрина','3D display')}))addTab(k,v);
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
    refreshTabs();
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
    if(total>wallet){location.assign('/missions');return;}
    const list=need.map(nameOf).join(', ');
    busy=true;sync();
    try {
      const prompt=t('Одяг 3D-моделі не зміниться. Додати до колекції','Your 3D outfit stays the same. Add to collection')+' · '+list+
        (need.length===3?t(' зі знижкою 10%',' at 10% off'):'')+'? '+wallet+' − '+total+' = '+(wallet-total)+' OC';
      if(!await confirmSheet(prompt,t('Купити за ','Buy for ')+total+' OC')||!modal.open)return;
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
      for(const b of rack.children)if(keys.includes(b.dataset.piece)) {
        const caption=b.querySelector('.wc-caption');
        if(caption)caption.textContent=b.title;
      }
      notice(t('У гардеробі · Залишок ','Added · Balance ')+wallet+' OC');
    } catch(e) {
      notice(e.rejected?e.message:t('Оновіть сторінку, щоб перевірити покупку.','Refresh to check your purchase.'));
    } finally {busy=false;sync();}
  };

  save.onclick=async()=>{
    if(guarded()||save.disabled||save.hidden)return;
    if(personal)return personal.save();
    busy=true;sync();
    try {
      if(studio) {
        await studio.save(studioTone);
        notice(t('Колір збережено','Colour saved'));
      } else {
        const data=await postJson('/avatar/save',{avatar:draft,previous:saved});
        if(!data.ok||!data.avatar)throw Error();
        saved=data.avatar;draft=outfit={...saved};
        root.querySelector('.world-room').dataset.scene=saved.scene;
        notice(t('Комплект збережено','Outfit saved'));
      }
    } catch(e) {
      notice(e.status===409?t('Образ змінився в іншій вкладці. Оновіть сторінку.','Your look changed in another tab. Reload the page.'):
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
    if(e.altKey||e.metaKey||e.ctrlKey||guarded()||e.target.closest('[role=slider]'))return;
    const at=personal?.index??pending;
    const delta={ArrowLeft:-1,ArrowRight:1,Home:-at,End:rack.children.length-1-at}[e.key];
    if(!Number.isInteger(delta))return;
    e.preventDefault();step(delta);rack.children[personal?.index??pending]?.focus({preventScroll:true});
  };

  const pattern=/^#(?:wardrobe|piece=([a-z0-9_]{1,48})(?:&runway=([1-6]))?|outfit=([1-6]))$/;
  async function route(event) {
    const match=pattern.exec(location.hash);
    if(!match) {
      visit++;
      if(modal.open){stop();modal.close();}
      return;
    }
    if(guarded())return;
    const id=++visit;
    if(!modal.open) {
      back=event?.oldURL?new URL(event.oldURL).hash:'';
      if(pattern.test(back))back='';
      modal.showModal();
    }
    stop();notice('');
    // Other controls must not open an old slot while the owner is resolved.
    sections.disabled=$('.wc-inventory').disabled=true;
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
            import('./personal-store.js?v=3').then(store=>store.listAvatars(owner)),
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
    sections.disabled=$('.wc-inventory').disabled=false;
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
    expand(!['personal','portrait','coats','choose'].includes(slot));
  }
  function close(hash) {
    if(guarded())return;
    if(zoomed()){zoom(false);return;}
    history.replaceState(history.state,'',location.pathname+location.search+hash);
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  }
  modal.oncancel=event=>{event.preventDefault();close(back);};
  $('.wc-close').onclick=()=>{zoom(false);close(back);};
  $('.wc-logo').onclick=$('.wc-dock button').onclick=()=>{zoom(false);close('');};
  window.addEventListener('hashchange',route);
  window.addEventListener('pagehide',e=>{if(!e.persisted){visit++;stop();}});
  route();
})();
