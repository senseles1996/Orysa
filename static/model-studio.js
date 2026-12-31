// The editor and the public profile mount the same actor. No images are uploaded.
(() => {
  const uk=document.documentElement.lang==='uk';
  const t=(a,b)=>uk?a:b;
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  // Slots 0–2 belong to the original avatar-specific outfits. Every rig
  // uses the same shared top IDs from 3 onwards; never reorder them.
  const styleLimits={topStyle:7,bottomStyle:3,shoeStyle:2,hairStyle:3,tone:6,upper:3,lower:3,hair:4};
  const sharedTops={
    3:{name:t('В’язаний светр','Fisherman knit'),collection:t('Повсякденний','Casual'),mark:'M8 4 3 7l2 5 3-1v9h8v-9l3 1 2-5-5-3-2 2h-4ZM9 8h6m-6 3h6m-6 3h6m-6 3h6'},
    4:{name:t('Кардиган','Cardigan'),collection:t('Елегантний','Smart casual'),mark:'M8 4 3 7l2 5 3-1v9h8v-9l3 1 2-5-5-3-4 5Zm4 5v11m2-8h.01m0 3h.01m0 3h.01'},
    5:{name:t('Спортивна кофта','Track top'),collection:t('Спортивний','Sport'),mark:'M8 4 3 7l2 5 3-1v9h8v-9l3 1 2-5-5-3-2 2h-4Zm2 12 2-5 1 4h2'},
    6:{name:t('Ділова сорочка','Dress shirt'),collection:t('Діловий','Business'),mark:'M8 4 3 7l2 5 3-1v9h8v-9l3 1 2-5-5-3-2 2h-4Zm0 0 4 5 4-5m-4 5v11m2-8h.01m0 3h.01m0 3h.01'},
    7:{name:t('Преміальний жакет','Premium jacket'),collection:t('Преміальний','Premium'),mark:'M9 4 4 6l1 14h14l1-14-5-2-3 7Zm3 7v9M9 4l-2 6 5 4m3-10 2 6-5 4m2 3h.01'}
  };
  const validStyle=(key,value)=>Number.isInteger(value)&&value>=0&&value<=styleLimits[key];
  function lookPreset(value,model){
    const female=model===15||model===16,swapped=model===16||model===25;
    const fits={
      3:[swapped?0:1,female?0:1], // everyday bottoms and shoes
      4:[2,2],
      5:[female?2:swapped?1:0,female?1:0],
      6:[2,female?2:1],
      7:[2,2]
    };
    if(!validStyle('topStyle',value))return null;
    const [bottomStyle,shoeStyle]=fits[value]||[value,value];
    return {topStyle:value,bottomStyle,shoeStyle,upper:0,tone:0,lower:0};
  }
  function matchesPreset(config,value){
    const look=lookPreset(value,config.model);
    return !!look&&Object.keys(look).every(k=>(config[k]??0)===look[k]);
  }
  // The owner gets a second panel in the same profile. Keep a draft while
  // switching panels, and mount the editor only when it is actually opened.
  function profileTabs(root) {
    const bar=document.querySelector('header.topbar');
    if(!root.dataset.studio || !bar) return;
    const tabs=document.createElement('nav');
    tabs.className='pm-switch';
    tabs.setAttribute('role','tablist');
    tabs.setAttribute('aria-label',t('Мій профіль','My profile'));
    tabs.innerHTML=`<button id="pm-profile-tab" role="tab" aria-controls="world-room">${t('Профіль','Profile')}</button>
       <button id="pm-studio-tab" role="tab" aria-controls="portrait-editor" class="pm-entry">${t('3D-студія','3D Studio')}</button>`;
    const [home,studio]=tabs.children;
    const panel=document.createElement('section');
    panel.id='portrait-editor';
    panel.hidden=true;
    panel.dataset.settings=root.dataset.studio;
    panel.dataset.scan=root.dataset.scan||'';
    panel.dataset.revision=root.dataset.revision;
    panel.dataset.back=location.pathname;
    panel.setAttribute('role','tabpanel');
    panel.setAttribute('aria-labelledby',studio.id);
    root.setAttribute('role','tabpanel');
    root.setAttribute('aria-labelledby',home.id);
    panel.innerHTML=`<h1>${studio.textContent}</h1>`;
    root.after(panel);
    const share=bar.querySelector('[data-share-profile]');
    const menu=bar.querySelector('.loft-menu .more-grid');
    // Once the inline editor is mounted, keep just one 3D studio entry.
    // The standalone route remains available to direct links and My 3D.
    menu?.querySelector('a[href="/model"]')?.remove();
    const shareIcon=share?.parentElement;
    const shareLabel=document.createTextNode(t('Поділитися профілем','Share profile'));
    if(share && menu) {
      share.addEventListener('click',()=>{menu.closest('details').open=false;});
    }
    bar.after(tabs);
    document.body.classList.add('pm-own');
    let mounted=false;
    function route() {
      const selected=location.hash==='#studio';
      if(share && menu) {
        if(location.hash==='#world-room') {
          shareLabel.remove();
          shareIcon.prepend(share);
        } else if(share.parentElement!==menu) {
          share.append(shareLabel);
          menu.prepend(share);
        }
      }
      const changed=panel.hidden===selected;
      panel.hidden=!selected;
      document.body.classList.toggle('pm-editing',selected);
      for(const el of [home,studio]) {
        const active=(el===studio)===selected;
        el.setAttribute('aria-selected',String(active));
        el.tabIndex=active?0:-1;
      }
      if(selected && !mounted) { mounted=true;mount(panel,null); }
      else if(changed && selected)panel.dispatchEvent(new Event('studioshown'));
      if(changed && (selected || !location.hash)) window.scrollTo(0,0);
      if(!selected && mounted) panel.dispatchEvent(new Event('studiohidden'));
    }
    function choose(edit) {
      if(edit===!panel.hidden)return;
      const url=new URL(location.href);
      url.hash=edit?'studio':'';
      if(!edit){url.searchParams.delete('look');url.searchParams.delete('hairStyle');}
      history.pushState(history.state,'',url);
      window.dispatchEvent(new HashChangeEvent('hashchange'));
    }
    home.onclick=()=>choose(false);
    studio.onclick=()=>choose(true);
    tabs.onkeydown=e=>{
      if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
      e.preventDefault();
      const next=e.key==='Home'?home:e.key==='End'?studio:e.target===studio?home:studio;
      next.click();next.focus({preventScroll:true});
    };
    panel.addEventListener('click',e=>{
      if(!e.target.closest('.pm-back')||e.ctrlKey||e.metaKey||e.shiftKey)return;
      e.preventDefault();choose(false);home.focus();
    });
    window.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&!panel.hidden&&!document.querySelector('dialog[open]')){
        choose(false);home.focus();
      }
    });
    window.addEventListener('hashchange',route);
    window.addEventListener('pageshow',route);
    route();
  }
  // Only the server-rendered owner gets a local collection. Never populate a
  // guest draft, the public roster or a profile save payload from local bytes.
  let collection=null, pendingCollection=null;
  const localStore=()=>import('./personal-account.js?v=3');
  // Server inventory shared by the owner profile and its studio.
  let wardrobeItems=[];
  // Profile controls are independent of the local and remote avatar data.
  // Until the edit action moves into the menu its fallback overlaps Saved.
  function prepareOwner(profile) {
    const owner=profile?.querySelector('.loft-owner');
    if(!owner)return;
    profileTabs(profile);
    const summary=owner.querySelector('[data-edit-profile]');
    const account=document.querySelector('.loft-menu .more-grid');
    if(account) {
      const trigger=document.createElement('button');
      trigger.type='button';
      trigger.innerHTML=summary.innerHTML;
      trigger.append(document.createTextNode(t('Редагувати профіль','Edit profile')));
      trigger.dataset.editProfile='';
      delete summary.dataset.editProfile;
      summary.textContent=t('Закрити','Close');
      summary.setAttribute('aria-label',summary.textContent);
      summary.title=summary.textContent;
      const details=summary.closest('details');
      trigger.onclick=()=>{
        account.closest('details').open=false;
        details.open=true;
        details.querySelector('input[name=display_name]').focus({preventScroll:true});
      };
      account.prepend(trigger);
    }
    const form=owner.querySelector('form[action="/profile/edit"]');
    const bio=form.querySelector('textarea');
    const count=document.createElement('small');
    bio.after(count);
    const updateCount=()=>{ count.textContent=bio.value.length+' / '+bio.maxLength; };
    updateCount();
    bio.addEventListener('input',updateCount);
    form.querySelector('[name=display_name]').setAttribute('pattern','.*\\S.*');
    form.addEventListener('submit',()=>{
      const btn=form.querySelector('button[type=submit]');
      btn.disabled=true;
      btn.textContent=t('Зберігаємо…','Saving…');
    });
    window.addEventListener('pageshow',e=>{if (e.persisted) location.reload();});
  }
  function mount(editor,profile,roomDraft=false) {
    const inline=!!profile;
  const cover=inline && collection?.active;
  const preview=Number(profile?.dataset.previewModel);
  const saved=preview ? {model:preview,light:1,scene:0,frame:1,motion:0,angle:0} :
    JSON.parse(roomDraft ? profile.dataset.studio : editor?.dataset.settings || profile?.dataset.portrait || 'null');
  if(saved)saved.model=studioModelId(saved.model);
  if(saved && !studioRoster.includes(saved.model))saved.model=studioRoster[0];
  const owner=profile?.querySelector('.loft-owner');
  const active=!!saved?.active;
  if (!saved && !cover) {
    // A private model may be explored in the owner's room. Never replace
    // the public profile, a pinned cover or a device-only active avatar.
    if (owner && profile.dataset.studio) {
      const enter = () => {
        if (location.hash !== '#world-room') return;
        window.removeEventListener('hashchange',enter);
        mount(null,profile,true);
      };
      window.addEventListener('hashchange',enter);
      enter();
    }
    return;
  }
  const ownerKey=(editor||profile).dataset.scan;
  // Only an eligible owner receives this key in the server-rendered page.
  const canScan=!!ownerKey;
  let openOnLoad=!!editor&&canScan&&location.pathname==='/model'&&location.hash==='#scan';
  let capture=null,patch=null,fittedPatch=null,initialPatch=null,remember=false;
  let fitting=null,disposed=false,guestView=false,restoreFailed=false;
  // Keep the saved original available for Reset, but retire superseded
  // scans and temporary outfit bitmaps as soon as the editor drops them.
  function setFace(source,fitted=source) {
    for(const old of new Set([fittedPatch,patch])) {
      if(old && old!==initialPatch && old!==source && old!==fitted)old.image.close();
    }
    patch=source;
    fittedPatch=fitted;
  }
  async function restoreLocalFace() {
    try{
      const api=await import(versioned('/static/portrait-scan.js'));
      const record=await api.loadFace(ownerKey,Number((editor||profile).dataset.revision));
      const restored=await api.openPatch(record);
      if(disposed){restored?.image.close();return;}
      restoreFailed=false;
      initialPatch=patch=restored;
      remember=!!record;
    } catch { restoreFailed=true; }
  }
  let restorePatch=!cover && canScan && saved.features ? restoreLocalFace():null;
  let privateMode=!!cover, previous=null, shelf=null, rendererType='';
  let draft={...(cover||saved)}, viewer, epoch=0, busy=false, loaded=false, paused=false, tab='cast';
  const auth=!!document.querySelector('meta[name="csrf-token"]');
  const params=new URLSearchParams(location.search);
  const look=studioModelId(Number(params.get('look')));
  if (editor && studioRoster.includes(look)) {
    draft.model=look;
    draft.frame=0;
    draft.angle=0;
    draft.tone=0;
    draft.hair=0;
    draft.upper=0;
    draft.lower=0;
  }
  const clips={0:'Living',1:'Step',2:'Still',3:'Nod',4:'Glance',7:'Smile',8:'HipHop',9:'Salsa',
    10:'Waving',11:'Waving-Gesture',12:'Idle',13:'Walking-InPlace',
    14:'Peace',15:'ThumbsUp',16:'Salute',17:'Clapping',18:'Talking',19:'Samba',20:'ArmWave',21:'RunningMan',22:'Charleston',23:'Bboy'};
  const fullBody=mode=>mode===0||mode===1||mode>=8;
  const requested=Object.keys(clips).find(id=>clips[id]===params.get('move'));
  if(editor && requested && !privateMode && studioRoster.includes(draft.model)){
    draft.motion=Number(requested);
    if(fullBody(draft.motion))draft.frame=0;
    tab='motion';
  }
  const wardrobeModels=studioRoster;
  const modular=()=>wardrobeModels.includes(draft.model);
  const layered=cfg=>cfg.model===16?cfg.topStyle===1:cfg.model===15&&!cfg.topStyle;
  const parts=['hairStyle','topStyle','bottomStyle','shoeStyle'];
  function normalizeDraft() {
    if(!studioRoster.includes(draft.model))return;
    draft.emotion??=0;
    for(const key of parts){
      if(modular()){if(!validStyle(key,draft[key]))draft[key]=0;}
      else delete draft[key];
    }
    draft.upper??=0;
    draft.lower??=0;
    // Archived vest/base selections stay in saved data without fitting this rig.
    if(draft.motion===6)draft.motion=10;
  }
  if(!privateMode)normalizeDraft();
  if(editor && studioRoster.includes(look)){
    for(const field of ['upper','lower']){
      if(!/^[0-3]$/.test(params.get(field)))continue;
      draft[field]=Number(params.get(field));
      tab='style';
    }
  }
  // Jacket and shirt on the layered tops have separate colour controls.
  function dye(config,tone) {
    config.tone=tone;
    if(!layered(config))config.upper=0;
  }
  const palette=['','#201f25','#545663','#b7a7ce','#e9e0d6','#7c2540','#187671'];
  const hair=['','#292324','#9c5031','#d4b07a','#613248'];
  const roster=studioRoster, models=studioNames;
  const tones=t(['Оригінал','Чорний','Графіт','Лаванда','Айворі','Гранат','Бірюза'],
                ['Original','Black','Graphite','Lavender','Ivory','Garnet','Turquoise']);
  const hairLabels=t(['Оригінал','Темний','Мідний','Золотий','Сливовий'],
                     ['Original','Dark','Copper','Gold','Plum']);
  const frames=t(['На весь зріст','До пояса','Портрет'],['Full length','Waist up','Portrait']);
  const lights=t(['День','Захід','Неон'],['Day','Sunset','Neon']);
  const places=t(['Лофт','Зала','Місто'],['Loft','Hall','City']);
  const motions=t(['Живий образ','Крок','Без руху'],['Living portrait','Step','Still']);
  const names={cast:t('Образ','Look'),shape:t('Риси','Face'),style:t('Стиль','Style'),scene:t('Сцена','Scene'),motion:t('Рух','Motion')};
  const icon=path=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  const wrap=document.createElement('div');
  wrap.className='pm-set';
  wrap.innerHTML=`<div class="pm-land"><span class="pm-clouds"></span><span class="pm-haze"></span><span class="pm-sheen"></span></div><div class="pm-plane">
    <div class="pm-lens"><div class="pm-figure"><img alt="" draggable="false"></div></div></div>
    <div class="pm-touch" role="slider" aria-label="${t('Обертання моделі','Rotate model')}" tabindex="0"
       aria-valuemin="-180" aria-valuemax="180"></div>
    <div class="pm-guides" role="group" aria-label="${t('Керування сценою','Scene controls')}">
      ${['light','frame','scene'].map(key=>`<button type="button" data-guide="${key}"><span aria-hidden="true"></span></button>`).join('')}
      ${editor?`<button type="button" class="pm-shutter" hidden aria-label="${t('Три ракурси у 4К','Three angles in 4K')}" title="${t('Три ракурси у 4К','Three angles in 4K')}">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6H7L9 3h6l2 3h4a2 2 0 0 1 2 2v11q0 2-2 2H3q-2 0-2-2V8q0-2 2-2Z" fill="none" stroke="currentColor" stroke-width="1.4"/>
        <text fill="currentColor" x="12" y="17" text-anchor="middle" font-size="10" font-weight="650">4K</text></svg></button>`:''}
      <span class="pm-announcement" role="status"></span>
    </div>
    <button class="pm-play" type="button"></button>
    <output class="pm-state" role="status"></output>`;
  if(inline) {
    if (preview||cover||roomDraft) {
      profile.classList.add('pm-preview');
      const badge=document.createElement('span');
      badge.className='pm-badge';
      badge.textContent=t('Лише ви','Only you');
      wrap.append(badge);
    }
    profile.classList.add('pm-active');
    profile.querySelector('.loft-hero').prepend(wrap);
    if (owner) {
      const closer=owner.querySelector('[data-cover-select]');
      if(closer && active) {
        const hint=document.createElement('p');
        hint.textContent=t('Під час показу 3D-моделі обкладинка з допису прихована.','The 3D model currently takes priority over pinned cover photos.');
        closer.after(hint);
      }
    }
  } else {
    const title=editor.querySelector('h1').textContent;
    editor.innerHTML=`<div class="pm-view">
      <header><a class="pm-back" aria-label="${t('Назад','Back')}">${icon('M15 5 8 12l7 7')}</a>
        <h1>${title}</h1><button class="pm-reset" type="button" aria-label="${t('Скинути зміни','Reset changes')}">${icon('M4 4v6h6M4 10a8.4 8.4 0 1 1 .8 6')}</button>
      </header>
      <button class="pm-expand" type="button" aria-pressed="false"></button>
      <div class="pm-camera">${frames.map((f,i)=>`<button data-key="frame" data-value="${i}">${f}</button>`).join('')}</div>
    </div>
    <section class="pm-panel">
      <div class="pm-ident"><div class="pm-title"><small>${t('3D-ОБКЛАДИНКА','3D COVER')}</small><h2></h2></div>
        ${ownerKey?`<div class="pm-audience" hidden role="group" aria-label="${t('Перегляд аватара','Avatar preview')}">
          <button type="button" data-view="local" title="${t('З фото на цьому пристрої','With the photo on this device')}">${t('Бачу я','My view')}</button>
          <button type="button" data-view="guest" title="${t('Вигляд профілю без текстури фото','Profile view without the photo texture')}">${t('Бачать інші','Visitor view')}</button>
        </div>`:''}
        ${ownerKey?`<button type="button" class="pm-mine" aria-label="${t('Мої 3D','My 3D')}">${icon('M12 2 3 7v10l9 5 9-5V7L12 2ZM3 7l9 5 9-5M12 12v10')}<span>${t('Мої 3D','My 3D')}</span></button>`:''}
        <a class="pm-source"></a>
        ${canScan?`<button class="pm-scan" type="button">${icon('M8 3H5a2 2 0 0 0-2 2v3m13-5h3a2 2 0 0 1 2 2v3M3 16v3a2 2 0 0 0 2 2h3m8 0h3a2 2 0 0 0 2-2v-3M8 9v2m8-2v2m-7 4q3 3 6 0')}<span></span></button>`:''}</div>
      ${ownerKey?`<output class="pm-refit-note" hidden role="status"></output>`:''}
      <div class="pm-tabs" role="tablist" aria-label="${t('Налаштування аватара','Avatar controls')}">${Object.keys(names).map(key=>
        `<button type="button" role="tab" id="pm-tab-${key}" aria-controls="pm-options" data-tab="${key}">${names[key]}</button>`).join('')}</div>
      <div class="pm-options" role="tabpanel" id="pm-options"></div>
      <div class="pm-commit">
      ${auth?`<button type="button" class="pm-save">${t('Зберегти в профілі','Save to profile')}</button>`:
      `<a class="pm-save" href="/login#model">${t('Увійти й зберегти','Sign in to save')}</a>`}
      ${auth&&active?`<button class="pm-remove" title="${t('Повернути звичайну обкладинку','Restore regular cover')}">${t('Зняти 3D','Remove 3D')}</button>`:''}
      </div></section>`;
    editor.querySelector('.pm-back').href=editor.dataset.back;
    editor.querySelector('.pm-view').prepend(wrap);
    const glass=editor.querySelector('.pm-panel');
    const expand=editor.querySelector('.pm-expand');
    function focusView(value) {
      glass.inert=value;
      editor.classList.toggle('pm-focused',value);
      expand.setAttribute('aria-pressed',String(value));
      expand.setAttribute('aria-label',value?t('Показати налаштування','Show controls'):t('На весь екран','Full screen view'));
      expand.title=expand.getAttribute('aria-label');
      expand.innerHTML=icon(value?
        'M4 9h5V4m6 0v5h5m0 6h-5v5m-6 0v-5H4':'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5');
    }
    focusView(params.get('view')==='focus');
    expand.onclick=()=>focusView(!editor.classList.contains('pm-focused'));
    window.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&!editor.hidden&&editor.classList.contains('pm-focused')&&!document.querySelector('dialog[open]')){
        e.stopImmediatePropagation();focusView(false);expand.focus({preventScroll:true});
      }
    },true);
    const measure=()=>{
      if(!editor.hidden && glass.offsetHeight)editor.style.setProperty('--sheet-h',glass.offsetHeight+'px');
    };
    const observer=new ResizeObserver(measure);
    observer.observe(glass);
    editor.addEventListener('studioshown',measure);
    // The portrait sheet can be taller than the next landscape viewport.
    // Interpolating those insets would collapse the canvas to zero on turn.
    let resizeFrame;
    window.addEventListener('resize',()=>{
      if(editor.hidden)return;
      editor.classList.add('pm-resizing');
      measure();
      cancelAnimationFrame(resizeFrame);
      resizeFrame=requestAnimationFrame(()=>{
        resizeFrame=requestAnimationFrame(()=>editor.classList.remove('pm-resizing'));
      });
    });
    measure();
  }
  const find=s=>wrap.querySelector(s);
  const fig=find('.pm-figure'), touch=find('.pm-touch'), state=find('.pm-state'), play=find('.pm-play');
  const inFitting=()=>!!wrap.closest('.wc-studio-host');
  const inRoom=()=>inline && document.body.classList.contains('in-loft') && !inFitting();
  let greeting=null;
  let manualPlay=false,posterOnly=false,showJoints=false;
  function setPosterOnly(value) {
    if(posterOnly===value)return;
    posterOnly=value;
    wrap.classList.toggle('pm-poster',value);
    if(!editor)return;
    editor.classList.toggle('pm-poster-only',value);
    if(value&&['shape','motion'].includes(tab))tab='cast';
    build();
  }
  function playStudio(){
    if(!viewer||!loaded)return;
    viewer.pose(draft.motion===1?'walk':draft.motion===2?'still':'idle');
  }
  function animate() {
    const stopped=paused||draft.motion===2||(reduced.matches&&!(manualPlay&&!privateMode));
    const behind=inline ? document.body.classList.contains('pm-editing') ||
      (!inFitting() && !!document.querySelector('.profile-wardrobe[open]')) : editor.hidden;
    if(greeting) {
      if(!behind&&loaded&&!privateMode&&inRoom()&&cameraFrame()===0&&!reduced.matches&&!paused) {
        viewer.suspend(false);
        viewer.pose('idle',greeting);
        return;
      }
      greeting=null;
      applyPortrait();
    }
    viewer?.suspend(stopped||behind||!loaded||(roomDraft&&!inRoom()&&!inFitting()));
    if(privateMode)viewer?.pose(draft.motion,draft.gesture,draft.emotes);
    else playStudio();
    play.setAttribute('aria-label',stopped?t('Відтворити','Play'):t('Пауза','Pause'));
    play.hidden=(reduced.matches && privateMode) || (inline && draft.motion===2) || (privateMode && (!loaded||!viewer?.animated));
    play.innerHTML=icon(stopped?'M7 4l12 8-12 8Z':'M9 5v14M15 5v14');
    wrap.classList.toggle('pm-static',stopped||behind);
  }
  play.onclick=()=>{
    if(draft.motion===2) {
      draft.motion=0;
      paused=false;
      manualPlay=true;
      applyPortrait();
    } else if(reduced.matches && !manualPlay && !privateMode){
      manualPlay=true;
      paused=false;
    }
    else paused=!paused;
    animate();syncButtons();
  };
  reduced.addEventListener('change',()=>{manualPlay=false;animate();});
  // The cover, room and fitting camera have independent lifetimes. Only the
  // editor writes to a saveable draft. Keep room choices across a fitting.
  const guides=find('.pm-guides'), pins=[...guides.querySelectorAll('[data-guide]')];
  const symbols={
    light:'M12 7a5 5 0 1 0 0 10 5 5 0 1 0 0-10M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
    frame:'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5M12 8a2 2 0 1 0 0 4 2 2 0 1 0 0-4M8 17c0-4 8-4 8 0',
    scene:'M4 4h16v16H4zM4 17l5-6 4 4 3-3 4 5M15 8h.01'
  };
  for(const b of pins)b.insertAdjacentHTML('beforeend',icon(symbols[b.dataset.guide]));
  const land=find('.pm-land');
  const backdrop=document.createElement('span');
  backdrop.className='pm-place room-art';
  land.prepend(backdrop);
  const namedRoom=()=>{
    const stage=profile?.querySelector('.world-room');
    return stage?.dataset.preview || stage?.dataset.scene;
  };
  let fittingRoom;
  const opensScenes=()=>!!owner && inRoom() && !!namedRoom();
  const nextValue=key=>{
    const n=current()[key]+1;
    if(key!=='scene' || !room?.place)return n%3;
    // The city backdrop and the stock studio room use the same image.
    return n===2 && room.place==='studio' ? 3 : n%4;
  };
  let room=null, tipTimer, fading;
  function cameraFrame() { return inRoom() && room ? room.frame : draft.frame; }
  function current() { return inRoom() && room ? room : draft; }
  const labels={frame:frames,light:lights,scene:[...places,t('Кімната','Room')]};
  const group={frame:t('Камера','Camera'),light:t('Світло','Light'),scene:t('Сцена','Scene')};
  function syncGuides(activePin) {
    clearTimeout(tipTimer);
    const entry=inline && !inRoom();
    for(const b of pins) {
      const key=b.dataset.guide;
      const next=nextValue(key);
      const picker=key==='scene' && opensScenes();
      const title=entry?t('У кімнату','Enter room'):picker?t('Обрати сцену','Choose scene'):group[key]+' · '+labels[key][next];
      b.hidden=entry && key!=='frame';
      const value=labels[key][current()[key]];
      b.setAttribute('aria-label',inRoom()&&!picker ? group[key]+' · '+value+
        t('. Далі — ','. Next — ')+labels[key][next] : title);
      b.classList.toggle('pm-lit',b===activePin);
      b.classList.toggle('pm-picker',picker);
      b.firstElementChild.textContent=entry?title:picker?t('Сцени','Scenes'):inRoom()?
        (key==='frame'&&cameraFrame()===0?t('Зріст','Full'):value):b===activePin?value:group[key];
    }
    if(activePin) {
      const key=activePin.dataset.guide;
      find('.pm-announcement').textContent=group[key]+' · '+labels[key][current()[key]];
      tipTimer=setTimeout(()=>syncGuides(),1900);
    }
  }
  function environment() {
    const {scene,light}=current();
    const place=scene===3 ? room.place : '';
    if(!reduced.matches && wrap.hasAttribute('data-scene') && !inFitting() &&
       (wrap.dataset.scene!==String(scene) || (backdrop.dataset.scene||'')!==place)) {
      // Crossfade just the previous painted backdrop, never the actor/canvas.
      fading?.remove();
      const old=land.cloneNode(true);
      old.classList.add('pm-fading');
      old.style.backgroundImage=getComputedStyle(land).backgroundImage;
      old.style.filter=getComputedStyle(land).filter;
      land.after(old);
      fading=old;
      const fade=old.animate([{opacity:1},{opacity:0}],{duration:480,easing:'ease-out'});
      fade.onfinish=()=>{old.remove();if(fading===old)fading=null;};
    }
    if(place)backdrop.dataset.scene=place;
    else delete backdrop.dataset.scene;
    wrap.dataset.scene=scene;
    wrap.dataset.light=light;
    // The large window is on the left. Keep these derived light indices
    // local to rendering, so saved and shared settings remain in 0..2.
    const coast=['riviera','penthouse'].includes(inFitting()?fittingRoom:place);
    wrap.classList.toggle('pm-riviera',coast);
    viewer?.light(coast ? 3+Number(light) : light);
  }
  guides.onclick=e=>{
    const b=e.target.closest('[data-guide]');
    if(!b || busy || capture || inFitting())return;
    e.stopPropagation();
    if(inline && !inRoom()) {profile.openLoftPanel('#world-room');return;}
    const key=b.dataset.guide, config=current();
    if(key==='scene' && opensScenes()) {profile.openLoftPanel('#piece='+namedRoom());return;}
    config[key]=nextValue(key);
    if(key==='frame')frameScene();
    else environment();
    syncButtons();
    syncGuides(b);
  };
  // The scanned heads are not all on the body's axis. Project the offsets
  // from runway/portrait.js through the lens in viewer.js onto a 1:3 figure.
  const headX={8:.002,9:.008,10:.002,11:.005,12:.041,13:.004,14:-.011};
  let axisOffset=0;
  function frameScene() {
    const frame=cameraFrame();
    wrap.dataset.frame=frame;
    if(frame!==0&&greeting){greeting=null;applyPortrait();animate();}
    viewer?.frame(frame);
    // The waist shot targets the midpoint between the head and torso.
    const zoom=[0,.97,inline?3.9:3.56][frame];
    axisOffset=.947*zoom*(headX[draft.model]||0);
    // Leave the renderer enough width for shoulders when the axis moves.
    fig.parentElement.style.setProperty('--overscan',(-100*axisOffset).toFixed(3)+'cqh');
    alignHead(draft.angle*Math.PI/180);
  }
  function alignHead(radians) {
    fig.style.setProperty('--face-shift',(-300*axisOffset*Math.cos(radians)).toFixed(3)+'%');
  }
  function turn(angle) {
    draft.angle=Math.round(angle);
    if(draft.angle>180||draft.angle< -180) draft.angle=((draft.angle+540)%360+360)%360-180;
    const radians=draft.angle*Math.PI/180;
    if(!reduced.matches)wrap.style.setProperty('--parallax',(-1.9*Math.sin(radians)).toFixed(3)+'%');
    alignHead(radians);
    viewer?.turn(radians);
    touch.setAttribute('aria-valuenow',draft.angle);
    touch.setAttribute('aria-valuetext',draft.angle+'°');
  }
  let finger=null;
  touch.onpointerdown=e=>{
    // A second finger belongs to the browser's pinch gesture.
    if(!e.isPrimary){finger=null;return;}
    if(e.button||busy)return;
    touch.setPointerCapture(e.pointerId);
    finger={x:e.clientX,y:e.clientY,start:e.timeStamp,angle:draft.angle,id:e.pointerId};
  };
  touch.onpointermove=e=>{
    if(busy) return;
    if(finger && finger.id===e.pointerId){
      // Lock the direction once. The inline cover still scrolls with the page.
      const dx=e.clientX-finger.x,dy=e.clientY-finger.y;
      if(!finger.axis && Math.hypot(dx,dy)>7)
        finger.axis=!inline && Math.abs(dy)>1.3*Math.abs(dx)?'frame':'turn';
      if(finger.axis==='turn')turn(finger.angle+dx*.67);
    }
    else if(e.pointerType==='mouse') viewer?.gaze(e.offsetX/touch.clientWidth*2-1);
  };
  touch.onpointerup=e=>{
    if(!finger||finger.id!==e.pointerId||busy)return;
    const {axis,x,y,start}=finger;
    finger=null;
    if(axis==='frame') {
      const dy=e.clientY-y;
      if(Math.abs(dy)<Math.max(38,Math.abs(e.clientX-x)*1.2))return;
      const next=draft.frame-Math.sign(dy);
      if(!frames[next])return;
      draft.frame=next;
      frameScene();
      syncButtons();
      syncGuides();
      find('.pm-announcement').textContent=group.frame+' · '+frames[next];
      return;
    }
    if(axis||paused||e.timeStamp-start>360)return;
    const box=touch.getBoundingClientRect();
    viewer?.react?.(Math.max(-1,Math.min(1,2*(e.clientX-box.left)/box.width-1)));
  };
  touch.onpointerleave=()=>viewer?.gaze(0);
  touch.onpointercancel=touch.onlostpointercapture=e=>{
    if(finger?.id===e.pointerId)finger=null;
  };
  touch.ondblclick=()=>turn(0);
  touch.onkeydown=e=>{
    if(busy) return;
    const angle={ArrowLeft:draft.angle-10,ArrowRight:draft.angle+10,Home:0,End:180}[e.key];
    if(angle!==undefined) { e.preventDefault();turn(angle); }
  };
  function applyPortrait() {
    if(!loaded||privateMode)return;
    // A prize is an equipped overlay. Keep the original saved outfit and the
    // wardrobe preview intact so unequipping works across reloads and devices.
    const wear=!inFitting()&&profile?.dataset.journeyWear;
    const enabled=wear&&studioRoster.includes(draft.model);
    const settings=enabled?{...draft,wear,upper:wear==='surf'?2:3,tone:0}:draft;
    viewer.portrait(greeting?{...settings,motion:11}:settings,guestView?null:fittedPatch);
  }
  if(profile){
    profile.addEventListener('journey-dress',applyPortrait);
  }
  let costume;
  const costumes=()=>[0,1].map(i=>costume(draft,i,wardrobeItems));
  function compose() {
    wrap.classList.toggle('pm-person',privateMode);
    wrap.classList.toggle('pm-empty',privateMode&&!draft.id);
    frameScene();
    environment();
    syncGuides();
    if(loaded&&privateMode)viewer?.wear?.(...costumes());
    applyPortrait();
    turn(draft.angle);
    animate();
  }
  async function load() {
    if(showJoints)setJoints(false);
    manualPlay=false;
    const token=++epoch, model=draft.model;
    fitting?.abort();
    fitting=null;
    let pending=null;
    loaded=false;
    const type=!privateMode?'catalog':draft.partner?'duo':'private';
    if(rendererType!==type) {
      viewer?.dispose();
      viewer=null;
      rendererType=type;
    }
    setFace(patch,null);
    fig.setAttribute('aria-busy','true');
    viewer?.suspend(true);
    fig.classList.remove('live');
    frameScene();
    if(!privateMode)fig.querySelector('img').src=versioned('/static/portrait-'+model+'.webp');
    state.textContent=t('Завантаження 3D…','Loading 3D…');
    syncButtons();
    try {
      if(privateMode) {
        if(posterOnly){posterOnly=false;wrap.classList.remove('pm-poster');editor?.classList.remove('pm-poster-only');}
        if(draft.id) {
          const ids=draft.partner?[draft.id,draft.partner]:[draft.id];
          const [module,buffers,clothes]=await Promise.all([
            import(versioned('/static/personal-viewer.js')),
            localStore().then(store=>Promise.all(ids.map(id=>store.readAvatar(ownerKey,id)))),
            import('./personal-fit.js?v=1')
          ]);
          if(token!==epoch)return;
          if(buffers.some(b=>!b))throw Error('Missing avatar');
          const create=type==='duo'?module.duoViewer:module.viewer;
          viewer ||= create({preview:inline,onFallback:animate});
          costume=clothes.costume;
          await viewer.select(fig,...buffers,...costumes());
          if(token!==epoch)return;
          loaded=true;
        } else {
          viewer?.dispose();viewer=null;
        }
        compose();
        fig.removeAttribute('aria-busy');
        state.textContent='';
        syncButtons();
        return;
      }
      const module=await import(versioned('/static/runway-3d.js'));
      if (token!==epoch) return;
      await restorePatch;
      if(token!==epoch)return;
      const source=patch;
      if(source && source.num!==model) {
        const job=fitting=new AbortController();
        const timeout=setTimeout(()=>job.abort(),15000);
        try {
          const api=await import(versioned('/static/portrait-scan.js'));
          if(token!==epoch)return;
          pending=await api.retarget(source,model,versioned,job.signal);
        } catch {
          // The base look is usable offline. Keep the source for retry,
          // local storage and removal instead of discarding the whole viewer.
          if(token!==epoch)return;
          // A failed fit should not change the owner's chosen preview.
        } finally {
          clearTimeout(timeout);
          if(fitting===job)fitting=null;
        }
        if(token!==epoch)return;
      }
      viewer ||= module.viewer(assetV,{preview:inline,wide:true});
      await viewer.select(fig,model-1,editor?undefined:draft);
      if (token!==epoch) return;
      setFace(source,source?.num===model?source:pending);
      pending=null;
      loaded=true;
      setPosterOnly(!fig.classList.contains('live'));
      compose();
      fig.removeAttribute('aria-busy');
      state.textContent='';
      syncButtons();
      if(openOnLoad&&!disposed&&location.hash==='#scan') {
        openOnLoad=false;
        openScanner();
      }
    } catch {
      if (token!==epoch) return;
      loaded=false;
      setFace(patch,null);
      viewer?.dispose();viewer=null;
      fig.classList.remove('live');
      fig.removeAttribute('aria-busy');
      syncButtons();
      const retry=document.createElement('button');
      retry.textContent=t('Завантажити 3D знову','Reload 3D');
      retry.onclick=load;
      state.replaceChildren(retry);
    } finally {
      pending?.image.close();
      if(inline && profile.roomActor && token===epoch)
        profile.dispatchEvent(new Event('studio-wardrobe-ready'));
    }
  }
  window.addEventListener('pagehide',e=>{
    if(e.persisted || disposed)return;
    disposed=true;
    epoch++;
    fitting?.abort();
    viewer?.dispose();
    setFace(null);
    initialPatch?.image.close();
    initialPatch=null;
  });
  function syncButtons() {
    if (!editor) return;
    find('.pm-shutter').hidden=!loaded||privateMode||posterOnly||!viewer?.still;
    editor.querySelectorAll('[data-key]').forEach(b=>{
      const key=b.dataset.key;
      const custom=key==='look'&&draft.fit||key==='partnerLook'&&draft.partnerFit;
      b.setAttribute('aria-pressed',String(!custom&&draft[key]===+b.dataset.value));
    });
    if(privateMode) {
      const fallback=shelf?.sync(draft,loaded,index=>viewer?.canDress?.(index),loaded&&viewer?.canPerform?.(),loaded&&viewer?.motions?.());
      if(Number.isInteger(fallback)&&draft.motion!==fallback){draft.motion=fallback;compose();syncButtons();return;}
      editor.querySelector('.pm-camera').hidden=!draft.id;
      editor.querySelector('.pm-expand').hidden=!draft.id;
      return;
    }
    editor.querySelectorAll('[data-set]').forEach(b=>{
      const on=matchesPreset(draft,Number(b.dataset.set));
      b.setAttribute('aria-pressed',String(on));
    });
    editor.querySelectorAll('[data-tab]').forEach(b=>{
      const selected=tab===b.dataset.tab;
      b.setAttribute('aria-selected',String(selected));
      b.tabIndex=selected?0:-1;
    });
    editor.querySelector('h2').textContent=models[draft.model];
    const link=editor.querySelector('.pm-source');
    editor.querySelector('.pm-ident small').textContent=t('3D-АВАТАР','3D AVATAR');
    link.href='/shop';
    link.textContent=t('Магазин','Shop');
    const scan=editor.querySelector('.pm-scan');
    link.hidden=!!scan&&tab!=='style';
    if(scan) {
      scan.hidden=tab==='style';
      scan.disabled=!!capture||!loaded||busy;
      scan.querySelector('span').textContent=draft.features?t('Моє обличчя','My face'):t('Сканувати','Scan face');
    }
    const local=loaded && !posterOnly && fittedPatch?.num===draft.model;
    editor.dataset.localFace=String(local);
    const audience=editor.querySelector('.pm-audience');
    if(audience) {
      const retryRestore=restoreFailed&&!patch&&!!draft.features;
      audience.hidden=(!patch&&!retryRestore)||posterOnly;
      editor.querySelector('.pm-title').hidden=!audience.hidden;
      const note=editor.querySelector('.pm-refit-note');
      note.hidden=!loaded||privateMode||!draft.features;
      if(!note.hidden){
        if(posterOnly)note.textContent=t('Щоб побачити обличчя в 3D, відкрийте сторінку в браузері з WebGL 2.','Open this page in a browser with WebGL 2 to see the face in 3D.');
        else if(retryRestore)note.textContent=t('Не вдалося прочитати фото на пристрої. Натисніть «Бачу я», щоб повторити.','Could not read the local photo. Select My view to retry.');
        else if(patch&&!local)note.textContent=t('Фото не завантажилося. Натисніть «Бачу я», щоб повторити.','Photo unavailable. Select My view to retry.');
        else if(guestView||!patch)note.textContent=t('Видно риси обличчя без фото.','Facial proportions only. No photo is shown.');
        else if(patch!==initialPatch) {
          if(!note.querySelector('.pm-keep-scan')) {
            const label=document.createElement('label');
            const keep=document.createElement('input');
            keep.type='checkbox';
            keep.className='pm-keep-scan';
            keep.onchange=()=>{remember=keep.checked;};
            label.append(keep,' ',t('Залишити фото на аватарі лише в цьому браузері після збереження','Keep the photo on my avatar in this browser only after saving'));
            note.replaceChildren(label);
          }
          const keep=note.querySelector('.pm-keep-scan');
          keep.checked=remember;
          keep.disabled=!!capture||busy;
        }
        else if(!remember)note.textContent=t('Після збереження локальне фото буде видалено.','Saving will remove the local photo.');
        else note.textContent=t('Фото накладено лише в цьому браузері.','Photo applied only in this browser.');
      }
      for(const b of audience.children) {
        b.disabled=!loaded||busy||!!capture;
        b.setAttribute('aria-pressed',String((guestView||!local)===(b.dataset.view==='guest')));
      }
    }
    if(patch)editor.querySelector('h2').textContent=t('Мій аватар','My avatar');
    const submit=editor.querySelector('.pm-save');
    if(collection?.active)submit.textContent=t('Зберегти для інших','Save for visitors');
    if(submit.tagName==='A')submit.inert=!!capture;
    else submit.disabled=!loaded||busy||!!capture;
    const reset=editor.querySelector('.pm-remove');
    if(reset)reset.disabled=!!capture;
    const download=editor.querySelector('.pm-glb');
    if(download)download.disabled=!loaded||busy;
    const marker=editor.querySelector('.pm-joints');
    if(marker)marker.disabled=!loaded||busy||!!capture;
  }
  if (inline) {
    let started=false;
    const update=()=>{
      if(roomDraft) {
        const visible=inRoom();
        wrap.hidden=!visible&&!inFitting();
        profile.classList.toggle('pm-preview',visible);
        profile.classList.toggle('pm-active',visible);
        if(!visible){animate();return;}
      }
      if(profile.dataset.studio && location.hash==='#studio') {animate();return;}
      if(inRoom()) {
        const place=namedRoom();
        if(!room)room={frame:0,scene:draft.scene,light:draft.light,originAngle:draft.angle};
        if(room.place!==place)Object.assign(room,{place,scene:place?3:draft.scene});
      } else if(room&&!document.querySelector('.profile-wardrobe[open]')) {
        const angle=room.originAngle;
        room=null;
        if(draft.angle!==angle)turn(angle);
      }
      frameScene();
      environment();
      syncGuides();
      animate();
      guides.classList.toggle('pm-room-guides',inRoom());
      if(!started) {
        started=true;
        load();
      }
    };
    let host, prior;
    if(owner) {
      // Reparent the live actor. A second viewer would lose the local face
      // and duplicate the atlas, physics and WebGL context on small devices.
      const home=wrap.parentElement;
      profile.roomActor={
        draftModel:roomDraft?draft.model:null,
        // Keep the owner's room lens separate from the garment close-up.
        isPaused(id) {
          return !!cover && cover.id===id && (prior?.paused??paused);
        },
        // One temporary gesture using the existing renderer and skeleton.
        // No change to the saved pose, chosen clip, outfit or camera.
        callMiso(gesture) {
          if(privateMode || posterOnly || !loaded || !viewer || paused || reduced.matches ||
             !inRoom() || cameraFrame()!==0 || Math.abs(draft.angle)>65 ||
             ![0,1,2].includes(draft.motion))return false;
          greeting=gesture;
          applyPortrait();
          animate();
          return true;
        },
        releaseMiso(gesture) {
          if(greeting!==gesture)return;
          greeting=null;
          if(!disposed){applyPortrait();animate();}
        },
        framing() {
          if(room)return {frame:room.frame,light:room.light,angle:(prior?.draft||draft).angle};
        },
        restoreFraming(value) {
          if(!cover||!value||room)return;
          room={frame:value.frame,light:value.light,scene:draft.scene,originAngle:draft.angle};
          turn(value.angle);
        },
        previewScene(key) {
          if (!host || fittingRoom===key) return;
          fittingRoom=key;
          environment();
        },
        mount(display) {
          if(!host) {
            prior={draft,paused};
            draft={...draft,frame:0,light:room?.light??draft.light};
          }
          host?.classList.remove('wc-studio-host');
          host=display;
          host.classList.add('wc-studio-host');
          host.append(wrap);
          if(roomDraft)wrap.hidden=false;
          compose();
        },
        unmount() {
          if(!host)return;
          home.prepend(wrap);
          host.classList.remove('wc-studio-host');
          host=null;
          fittingRoom=undefined;
          if(roomDraft)wrap.hidden=!inRoom();
          ({draft,paused}=prior);
          prior=null;
          compose();
        },
        zoom(close) {
          if(!host)return;
          draft.frame=close?1:0;
          frameScene();
        }
      };
    }
    if(owner && cover) {
      profile.addEventListener('personal-saved',({detail:next})=>{
        if(!next || next.id!==draft.id || (next.partner||'')!==(draft.partner||''))return;
        const changes=new Map();
        for(const [id,look,fit] of [[next.id,'look','fit'],[next.partner,'partnerLook','partnerFit']]) {
          if(!id)continue;
          const before=prior?.draft||draft;
          if(next[look]!==before[look]||JSON.stringify(next[fit])!==JSON.stringify(before[fit]))
            changes.set(id,{look:next[look]??0,fit:next[fit]});
          for(const view of new Set([draft,before])) {
            view[look]=next[look];
            if(next[fit])view[fit]=next[fit];
            else delete view[fit];
          }
        }
        collection.active={...next};
        compose();
        document.getElementById('portrait-editor')?.dispatchEvent(
          new CustomEvent('studio-outfits',{detail:{active:next,changes}}));
      });
    } else if(owner && saved && !roomDraft) {
      const validTone=value=>Number.isInteger(value) && value>=0 && value<tones.length;
      profile.studioWardrobe={
        tones,palette,model:saved.model,canSave:active && !preview,
        get posterOnly(){return posterOnly;},
        get ready(){return loaded && !disposed && (posterOnly||fig.classList.contains('live'));},
        get failed(){return !loaded && !!state.querySelector('button') && !fig.hasAttribute('aria-busy');},
        get tone(){return saved.tone||0;},
        ...profile.roomActor,
        preview(tone) {
          if(posterOnly || !host || !validTone(tone))return;
          if(tone===saved.tone)Object.assign(draft,{tone,upper:saved.upper??0});
          else dye(draft,tone);
          applyPortrait();
        },
        async save(tone) {
          if(posterOnly || !host || !this.canSave || !this.ready || busy || !validTone(tone))throw Error();
          if(saved.tone===tone)return;
          busy=true;
          try {
            // Commit just the dye, never the fitting camera or temporary
            // rotation. Only the server's committed revision can advance.
            const revision=Number(profile.dataset.revision);
            const settings={...saved};
            dye(settings,tone);
            const response=await postJson('/model/save',{settings,revision});
            if(!response.ok || response.revision!==revision+1)throw Error();
            dye(saved,tone);
            dye(draft,tone);
            if(prior)dye(prior.draft,tone);
            profile.dataset.portrait=profile.dataset.studio=JSON.stringify(saved);
            profile.dataset.revision=String(response.revision);
            const panel=document.getElementById('portrait-editor');
            if(panel) {
              panel.dataset.settings=profile.dataset.studio;
              panel.dataset.revision=profile.dataset.revision;
              panel.dispatchEvent(new CustomEvent('studio-dye',{detail:tone}));
            }
            applyPortrait();
            if(ownerKey && saved.features) {
              try {
                const api=await import(versioned('/static/portrait-scan.js'));
                await api.saveFace(ownerKey,response.revision,null,{preserve:true});
              } catch {
                window.alert(t('Колір збережено. Не вдалося оновити локальне фото.',
                               'Colour saved. The local photo could not be updated.'));
              }
            }
          } finally {busy=false;}
        }
      };
      profile.dispatchEvent(new Event('studio-wardrobe-ready'));
    }
    window.addEventListener('hashchange',update);
    compose();update();
    return;
  }
  const options=editor.querySelector('.pm-options');
  const mine=editor.querySelector('.pm-mine');
  function showProfile() {
    // Reload the owner's profile from the committed selection. Avoid taking
    // a cross-document transition snapshot of the live private canvases.
    if(privateMode||editor.getAttribute('role')==='tabpanel'){
      history.replaceState(null,'',editor.dataset.back);
      location.reload();
    } else location.replace(editor.dataset.back);
  }
  async function openMine() {
    if(!mine||busy||privateMode||mine.disabled)return;
    mine.disabled=true;
    try {
      const [api,data]=await Promise.all([
        import(versioned('/static/personal-studio.js')),
        localStore().then(store=>store.listAvatars(ownerKey))
      ]);
      if(disposed||busy||capture||editor.hidden)return;
      collection=data;
      shelf ||= api.personalPanel({
        root:editor.querySelector('.pm-panel'),owner:ownerKey,t,icon,
        profile:showProfile,
        async readClip(file,signal) {
          const {readMotion}=await import(versioned('/static/gesture.js'));
          if(signal.aborted)return;
          return readMotion(file,versioned('/static/pose-worker.js'),signal,()=>{});
        },
        edit(clip) {
          draft.motion=5;draft.gesture=clip;delete draft.emotes;paused=false;
          compose();syncButtons();
        },
        choose(id,partner,config) {
          draft={angle:0,frame:0,light:1,scene:0,motion:0,...config,id,partner};
          paused=false;loaded=false;
          compose();load();
        },
        exit() {
          privateMode=false;
          editor.classList.remove('pm-personal-mode');
          editor.querySelector('.pm-camera').hidden=false;
          editor.querySelector('.pm-expand').hidden=false;
          draft=previous.draft;paused=previous.paused;previous=null;
          loaded=false;
          compose();build();load();
          mine.focus({preventScroll:true});
        }
      });
      previous={draft,paused};
      privateMode=true;
      editor.classList.add('pm-personal-mode');
      shelf.open(collection);
    } catch {
      state.textContent=t('Мої 3D недоступні. Перевірте сховище браузера.','My 3D unavailable. Check browser storage.');
    } finally {mine.disabled=false;}
  }
  async function startMine() {
    if(disposed)return;
    await openMine();
    if(privateMode||disposed)return;
    // The profile tab may have hidden the editor during the IndexedDB read.
    // Re-read the selection on return, since the wardrobe can change it.
    if(editor.hidden) {
      editor.addEventListener('studioshown',startMine,{once:true});
      return;
    }
    load();
  }
  if(mine)mine.onclick=openMine;
  function centerChoice() {
    const current=options.querySelector(':is(.pm-roster,.pm-outfits,.pm-tiles[data-section=topStyle],.pm-tiles[data-section=set]) [aria-pressed="true"]');
    const rail=current?.parentElement;
    if(!rail?.clientWidth)return;
    const item=current.getBoundingClientRect(), box=rail.getBoundingClientRect();
    rail.scrollLeft+=(item.left+item.right-box.left-box.right)/2;
  }
  editor.addEventListener('studioshown',()=>{animate();centerChoice();});
  const tabs=editor.querySelector('.pm-tabs');
  tabs.onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key)||busy)return;
    e.preventDefault();
    const items=Array.from(tabs.children).filter(b=>!posterOnly||!['shape','motion'].includes(b.dataset.tab));
    const index=items.indexOf(e.target)+(e.key==='ArrowLeft'?-1:1);
    const next=e.key==='Home'?items[0]:e.key==='End'?items[items.length-1]:items[(index+items.length)%items.length];
    next.click();next.focus({preventScroll:true});
  };
  if(editor.getAttribute('role')==='tabpanel') {
    editor.addEventListener('studio-dye',({detail:tone})=>{
      // Carry a wardrobe change into a pristine field. An independently
      // styled editor draft must survive switching tabs.
      const current=privateMode?previous.draft:draft;
      const follow=current.model===saved.model && current.tone===saved.tone &&
        (layered(current) || (current.upper??0)===(saved.upper??0));
      dye(saved,tone);
      if(!follow)return;
      dye(current,tone);
      if(!privateMode){applyPortrait();syncButtons();}
    });
    editor.addEventListener('studio-outfits',({detail})=>{
      shelf?.outfits(detail);
      if(privateMode){compose();syncButtons();}
    });
  }
  editor.querySelector('.pm-scan')?.addEventListener('click',openScanner);
  const buttons=(key,labels,colors)=>`<div class="pm-choices">${labels.map((label,i)=>
    `<button type="button" data-key="${key}" data-value="${i}" title="${label}" aria-label="${label}">${colors?`<i data-color="${colors[i]}"></i>`:label}</button>`).join('')}</div>`;
  const slider=(key,label)=>`<label class="pm-range">${label}<input type="range" min="-10" max="10" data-range="${key}" value="${draft[key]}"><output>${draft[key]}</output></label>`;
  function setJoints(enabled){
    showJoints=enabled;
    viewer?.joints?.(enabled);
    options.querySelector('.pm-joints')?.setAttribute('aria-pressed',String(enabled));
  }
  let category='topStyle',shapePage='emotions',facePage=0,dyeLayer='tone';
  // Hair links are a preview only. An explicit dance keeps full-body framing.
  const linkedCut=params.get('hairStyle');
  if(editor&&!privateMode&&wardrobeModels.includes(look)&&/^[0-3]$/.test(linkedCut)){
    draft.hairStyle=Number(linkedCut);
    if(!requested){category='hairStyle';draft.frame=2;tab='style';}
  }
  let movementPage=motionPageFor(draft.motion);
  const dressFields=['topStyle','bottomStyle','shoeStyle','hairStyle','tone','upper','lower','hair'];
  const sessionLooks=new Map();
  const readStyle=look=>Object.fromEntries(dressFields.map(k=>[k,look[k]??0]));
  function motionPageFor(id){
    if([20,21,22,23,8,9,19].includes(id))return 'dance';
    if(id===5)return 'own';
    return [3,7,10,11,14,15,16,17,18].includes(id)?'gestures':'calm';
  }
  function strip(key,choices,selected,label){
    return `<div class="pm-strip" role="group" aria-label="${label}">${choices.map(([value,name])=>
      `<button type="button" data-${key}="${value}" aria-pressed="${selected===value}">${name}</button>`).join('')}</div>`;
  }
  const colorLine=(key,label,labels,colors)=>`<div class="pm-tints"><span>${label}</span>${buttons(key,labels,colors)}</div>`;
  function imageTile(key,id,label,row,cols=4,rows=5){
    const x=id%cols*100/(cols-1),y=row*100/(rows-1);
    return `<button type="button" ${key==='set'?`data-set="${id}"`:`data-key="${key}" data-value="${id}"`} class="pm-tile" title="${label}" aria-label="${label}"><i aria-hidden="true" data-x="${x}" data-y="${y}"></i><span>${label}</span></button>`;
  }
  function sharedTile(key,id,style){
    const label=key==='set'?style.collection:style.name;
    // The legacy thumbnail atlas has only three tops. Use a catalogue symbol
    // rather than pretending one of its photos represents a new garment.
    return `<button type="button" ${key==='set'?`data-set="${id}"`:`data-key="${key}" data-value="${id}"`} class="pm-tile pm-collection-tile" title="${label}" aria-label="${label}"><div class="pm-collection-mark" aria-hidden="true">${icon(style.mark)}</div><span>${label}</span></button>`;
  }
  function paintTiles(){
    const faces=tab==='shape';
    const path=versioned('/static/'+(faces?'faces':'closet')+'-'+draft.model+'.webp');
    for(const item of options.querySelectorAll('.pm-tile i')){
      item.style.backgroundImage='url("'+path+'")';
      item.style.backgroundPosition=item.dataset.x+'% '+item.dataset.y+'%';
      item.style.backgroundSize=faces?'700% 300%':'400% 500%';
    }
    for(const i of options.querySelectorAll('[data-color]'))i.style.backgroundColor=i.dataset.color;
  }
  function localOutfit(write){
    if(!ownerKey||!modular())return null;
    // Only catalogue indices and tints, scoped to this account and actor.
    const key='orysa.outfit.1.'+ownerKey+'.'+draft.model;
    try{
      if(write===null){localStorage.removeItem(key);return null;}
      if(write)localStorage.setItem(key,JSON.stringify(readStyle(write)));
      const data=JSON.parse(localStorage.getItem(key));
      if(!data||!dressFields.every(k=>validStyle(k,data[k])))return null;
      return readStyle(data);
    }catch{
      if(write!==undefined)state.textContent=t('Сховище недоступне','Storage unavailable');
      return null;
    }
  }
  const garmentLink=()=>`<a class="pm-garments" href="${editor.closest('body.pm-own')?'#wardrobe':auth?'/me?tab=wardrobe':'/login#wardrobe'}">${t('Гардероб','Wardrobe')}</a>`;
  const downloadLink=()=>`<button class="pm-glb" type="button" title="${t('Оригінал без ваших змін','Original without your edits')}">${t('Оригінал GLB','Original GLB')}</button>`;
  function wardrobe(){
    const female=draft.model===15||draft.model===16;
    const swapped=draft.model===16||draft.model===25;
    const fit=labels=>swapped?[labels[1],labels[0],labels[2]]:labels;
    const cuts={
      15:t(['Хвилі','Хвіст','Дві коси','Чубчик'],['Waves','Ponytail','Twin braids','Side fringe']),
      16:t(['Пучок','Хвилі','Дві коси','Хвіст'],['Bun','Waves','Twin braids','Ponytail']),
      17:t(['Кучері','Назад','Брейди','Чубчик'],['Curls','Swept back','Cornrows','Side fringe']),
      25:t(['Коротка','Кучері','Пробір','Чубчик'],['Short crop','Short curls','Side part','Side fringe'])
    };
    const looks={
      set:fit(t(['Місто','Щодня','Вихідні'],['City','Everyday','Weekend'])),
      topStyle:fit(female?t(['Куртка','Худі','Светр'],['Jacket','Hoodie','Knit']):
        t(['Куртка','Лонгслів','Футболка'],['Jacket','Long sleeve','T-shirt'])),
      bottomStyle:fit(female?t(['Скінні','Кльош','Завужені'],['Skinny','Flared','Tapered']):
        t(['Карго','Джинси','Чиноси'],['Cargo','Jeans','Chinos'])).concat(t('Денім','Light denim')),
      shoeStyle:female?t(['Білі','Спорт','Чорні'],['White','Sport','Black']):t(['Спорт','Чорні','Замша'],['Sport','Black','Suede']),
      hairStyle:cuts[draft.model]
    };
    const shades=t(['Оригінал','Графіт','Індиго','Олива'],['Original','Graphite','Indigo','Olive']);
    const basic=['','#42414a','#364879','#706e43'];
    const shade=(key,title)=>colorLine(key,title,shades,basic);
    const hairColor=colorLine('hair',t('Волосся','Hair'),hairLabels,hair);
    const mainColor=colorLine('tone',t('Колір','Colour'),tones,palette);
    const links=`<div class="pm-links">${downloadLink()}${garmentLink()}</div>`;
    if(posterOnly)return links;
    if(!modular())return `<div class="pm-fixed-look"><span>${t('Готовий комплект · можна змінювати кольори','Fixed outfit · editable colours')}</span>
      <button type="button" data-switch-cast>${t('Змінити модель','Switch model')}</button></div>`+
      mainColor+shade('upper',t('Верх','Top'))+shade('lower',t('Низ','Bottom'))+`<div data-hair-row>${hairColor}</div>`+links;
    const stripBar=strip('rack',[
      ['set',t('Колекції','Collections')],['topStyle',t('Верх','Tops')],['bottomStyle',t('Низ','Bottoms')],
      ['shoeStyle',t('Взуття','Shoes')],['hairStyle',t('Зачіски','Hair')]
    ],category,t('Розділ гардероба','Wardrobe category'));
    const row=['topStyle','bottomStyle','shoeStyle','hairStyle','set'].indexOf(category);
    const cards=looks[category].map((name,i)=>imageTile(category,i,name,row)).join('')+
      (['set','topStyle'].includes(category)?Object.entries(sharedTops).map(([id,style])=>sharedTile(category,id,style)).join(''):'');
    let tools='';
    if(category==='topStyle'){
      const inner=layered(draft)&&dyeLayer==='upper';
      const label=layered(draft)?`<button type="button" class="pm-layer" data-layer="${inner?'tone':'upper'}" title="${t('Перемкнути шар','Switch layer')}">${inner?t('Під низ','Shirt'):t('Куртка','Jacket')} ${icon('M5 8h14l-3-3M19 16H5l3 3')}</button>`:t('Колір','Colour');
      tools=inner?shade('upper',label):colorLine('tone',label,tones,palette);
    }else if(category==='hairStyle')tools=hairColor;
    else if(category==='bottomStyle')tools=shade('lower',t('Колір','Colour'));
    else if(category==='shoeStyle')tools='';
    else{
      const favorite=localOutfit();
      tools=ownerKey?`<div class="pm-stash">
        <button type="button" data-outfit="store" title="${t('На цьому пристрої','On this device')}">${icon('M6 4q0-1 1-1h10q1 0 1 1v17l-6-4-6 4Z')}${favorite?t('Оновити','Update'):t('Запам’ятати образ','Keep this look')}</button>
        ${favorite?`<button type="button" data-outfit="use">${t('Мій образ','My look')}</button>
        <button type="button" data-outfit="clear" aria-label="${t('Забути образ на цьому пристрої','Forget local outfit')}">${icon('M4 7h16M10 3h4m-8 4 1 14h10l1-14m-8 4v6m4-6v6')}</button>`:garmentLink()}</div>`:links;
    }
    return stripBar+`<div class="pm-tiles" data-section="${category}" ${category==='hairStyle'?'data-hair-row':''}>${cards}</div>`+tools;
  }
  function applySet(look){
    Object.assign(draft,look,{frame:0});
    dyeLayer='tone';
    compose();syncButtons();
  }
  function faceControls(){
    const head=strip('subface',[['emotions',t('Емоції · 20','Expressions · 20')],['features',t('Риси й тіло','Face & body')]],shapePage,t('Обличчя','Face'));
    return head+(shapePage==='features'?slider('face',t('Обличчя','Face'))+slider('jaw',t('Щелепа','Jaw'))+
      slider('body',t('Статура','Build')):emotions());
  }
  function emotions(){
    const names=t(['Авто','Усмішка','Сміх','Подив','Тривога','Гнів','Сумнів','Підморгнути','Увага','Огида','Усмішка набік',
        'Захват','Сум','Страх','Цікавість','Гордість','Сором','Полегшення','Задума','Втома','Ніжність'],
      ['Auto','Smile','Laughter','Surprise','Worry','Anger','Doubt','Wink','Focus','Disgust','Smirk',
        'Delight','Sadness','Fear','Curiosity','Pride','Shyness','Relief','Pensive','Fatigue','Tenderness']);
    const first=1+4*facePage;
    const cards=names.slice(first,first+4).map((name,i)=>imageTile('emotion',first+i,name,Math.floor((first+i)/7),7,3));
    const dots=Array.from({length:5},(_,i)=>`<button type="button" data-faces="${i}" aria-label="${t('Сторінка','Page')} ${i+1}" aria-pressed="${facePage===i}"><i></i></button>`).join('');
    return `<div class="pm-tiles" data-section="emotions">${cards.join('')}</div>
      <div class="pm-pages">
        <button type="button" data-key="emotion" data-value="0">${names[0]}</button>
        <button type="button" data-faces="${(facePage+4)%5}" aria-label="${t('Попередні емоції','Previous expressions')}">${icon('M15 5 8 12l7 7')}</button>
        <div class="pm-dots">${dots}</div>
        <button type="button" data-faces="${(facePage+1)%5}" aria-label="${t('Наступні емоції','Next expressions')}">${icon('M9 5l7 7-7 7')}</button>
        <output aria-live="polite">${first}–${first+3}</output>
      </div>`;
  }
  let swipe;
  options.addEventListener('touchstart',e=>{
    swipe=e.target.closest('[data-section=emotions]')&&e.touches.length===1?e.touches[0]:null;
  },{passive:true});
  options.addEventListener('touchend',e=>{
    if(!swipe)return;
    const dx=e.changedTouches[0].clientX-swipe.clientX,dy=e.changedTouches[0].clientY-swipe.clientY;
    swipe=null;
    if(Math.abs(dx)>44&&Math.abs(dx)>1.6*Math.abs(dy)){
      facePage=(facePage+(dx<0?1:4))%5;build();
    }
  },{passive:true});
  function build() {
    if(showJoints&&tab!=='motion')setJoints(false);
    editor.dataset.tool=tab;
    options.setAttribute('aria-labelledby','pm-tab-'+tab);
    if(tab==='cast') {
      options.innerHTML=`<div class="pm-roster">${roster.map(i=>
        `<button data-key="model" data-value="${i}"><span><img src="${versioned('/static/portrait-'+i+'.webp')}" alt="" loading="eager"></span>${models[i]}</button>`).join('')}</div>
        <p>${posterOnly?t('Статичний перегляд. Для руху й налаштування зовнішності потрібен WebGL 2.','Still preview. Motion and appearance controls require WebGL 2.'):
          t('Поверніть модель пальцем. Подвійний дотик повертає її в центр.','Drag to rotate. Double tap to face forward.')}</p>
        <div class="pm-links">${downloadLink()}${garmentLink()}</div>`;
    } else if(tab==='shape') {
      options.innerHTML=faceControls();
      paintTiles();
    } else if(tab==='style') {
      options.innerHTML=wardrobe();
      paintTiles();
    } else if(tab==='motion') {
      motionControls();
    } else {
      options.innerHTML=`<div class="pm-line">${t('Світло','Light')}${buttons('light',lights)}</div>
      <div class="pm-line">${t('Місце','Place')}${buttons('scene',places)}</div>
      <button type="button" class="pm-scene-reset">${t('Відновити фон і світло','Restore backdrop and light')}</button>`;
    }
    // Style customises the current rig. Keep a single link to the owner's
    // full wardrobe even when a category has no outfit action row.
    const direct=editor.querySelector('.pm-ident .pm-garments');
    if(tab==='style'&&!options.querySelector('.pm-garments')){
      if(!direct){
        const source=editor.querySelector('.pm-source');
        source.insertAdjacentHTML('beforebegin',garmentLink());
        const shortcut=source.previousElementSibling;
        shortcut.title=shortcut.textContent;
        shortcut.setAttribute('aria-label',shortcut.title);
        shortcut.innerHTML=icon('M9 6a3 3 0 1 1 4 2.82q-1 .3-1 1.6v1L2 18q-1 2 1 2h18q2 0 1-2l-10-6.58');
      }
    }else direct?.remove();
    syncButtons();
    options.scrollTop=0;
    centerChoice();
  }
  function motionControls() {
    const names=motions.concat(t(['Кивок','Погляд'],['Nod','Glance']));
    if(draft.gesture)names.push(t('Мій жест','My gesture'));
    // IDs are shared by viewer, deep links and saved profile settings.
    names[7]=t('Усмішка','Smile');
    names[8]=t('Хіп-хоп','Hip-hop');
    names[9]=t('Сальса','Salsa');
    names[10]=t('Помах','Wave');
    names[11]=t('Вітання','Greeting');
    names[12]=t('Стійка','Idle');
    names[13]=t('Хода','Walk');
    names[14]=t('Знак миру','Peace');
    names[15]=t('Клас','Thumbs up');
    names[16]=t('Привіт','Say hi');
    names[17]=t('Оплески','Clap');
    names[18]=t('Розмова','Talking');
    names[19]=t('Самба','Samba');
    names[20]=t('Хвиля','Arm Wave');
    names[21]=t('Running Man','Running Man');
    names[22]=t('Чарльстон','Charleston');
    names[23]=t('Бі-бой','Bboy');
    const groups={calm:[0,12,2,1,13,4],gestures:[3,7,10,11,14,15,16,17,18],dance:[20,21,22,23,8,9,19],own:draft.gesture?[5]:[]};
    const chooser=strip('movegroup',[
      ['calm',t('Спокій','Basics')],['gestures',t('Жести','Gestures')],
      ['dance',t('Танці','Dance')],['own',t('Свій рух','Custom')]],movementPage,t('Види рухів','Motion type'));
    const labelJoints=t('Маяки','Joints');
    const joints=`<button type="button" class="pm-joints" aria-pressed="${showJoints}" aria-label="${labelJoints}"
      title="${labelJoints}">${icon('M9 4a3 3 0 1 0 6 0 3 3 0 1 0-6 0M12 7v7M4 8l8 2 8-2M7 21l5-7 5 7M3 8h1m16 0h1M6 21h1m10 0h1')}</button>`;
    const display=groups[movementPage].map(id=>
      `<button type="button" data-key="motion" data-value="${id}">${names[id]}</button>`).join('');
    options.innerHTML=`<div class="pm-motion-bar">${chooser}${joints}</div>
      <div class="pm-sequences" data-group="${movementPage}">${display}</div>`;
    if(movementPage!=='own')return;
    options.insertAdjacentHTML('beforeend',`<div class="pm-capture">
        <input type="file" hidden accept="video/*">
        <button type="button" class="pm-import">${t('Рух із відео','Motion from video')}</button>
        <output aria-live="polite"></output>
      </div>`);
    const start=options.querySelector('.pm-import'), input=options.querySelector('input');
    const note=options.querySelector('output');
    const label=start.textContent;
    const hint=t('Обличчя й плечі в кадрі. Беремо перші 3 с. Відео лишається на пристрої.',
                 'Choose your own clip. Face and shoulders, first 3 s. Video stays on this device.');
    const info=t('У профілі буде видно рух. Відео на сервер не передається.',
                 'The motion will appear on your profile. The video stays here.');
    start.title=hint;
    note.textContent=draft.motion===5?info:hint;
    start.onclick=()=>{
      if(capture) {stopCapture();return;}
      input.click();
    };
    input.onchange=async()=>{
      const file=input.files[0];
      if(!file||capture)return;
      input.value='';
      const job=new AbortController();
      capture=job;
      start.textContent=t('Скасувати','Cancel');
      note.textContent=t('Готуємо рух на пристрої…','Preparing on device…');
      syncButtons();
      try {
        const {readMotion}=await import(versioned('/static/gesture.js'));
        if(job.signal.aborted)return;
        const clip=await readMotion(file,versioned('/static/pose-worker.js'),job.signal,n=>{
          note.textContent=t('Зчитуємо рух','Reading motion')+' · '+n+' / 24';
        });
        if(capture!==job)return;
        draft.gesture=clip;delete draft.emotes;draft.motion=5;paused=false;
        capture=null;
        compose();build();
      } catch(error) {
        if(capture!==job)return;
        capture=null;
        start.textContent=label;
        note.textContent=error.message==='visibility'?t('Обличчя нечітке. Підійдіть ближче й спробуйте знову.','Move closer and keep your face in view.'):
          error.message==='still'?t('Рух ледь помітний. Повільно кивніть.','Little motion detected. Try a slow nod.'):
          t('Не вдалося зчитати рух. Спробуйте MP4 від 1,2 с до 120 МБ.','Try an MP4 over 1.2 s, up to 120 MB.');
        syncButtons();
      }
    };
  }
  function stopCapture(){
    if(!capture)return;
    capture.abort();capture=null;
    if(tab==='motion')build();else syncButtons();
  }
  function cancelScan() {
    stopCapture();
    shelf?.stop();
    document.querySelector('dialog.pm-scanner[open]')?.close();
    document.querySelector('dialog.pm-proof[open]')?.close();
  }
  editor.addEventListener('studiohidden',()=>{
    if(showJoints)setJoints(false);
    viewer?.suspend(true);
    cancelScan();
  });
  window.addEventListener('pagehide',cancelScan);

  function openScanner() {
    if(privateMode||busy||!loaded||capture||!canScan)return;
    const modal=document.createElement('dialog');
    const angles=t(['Прямо','Ліворуч','Праворуч'],['Front','Left','Right']);
    modal.className='pm-scanner';
    modal.setAttribute('aria-labelledby','scan-heading');
    modal.innerHTML=`<div class="scan-close"><img src="/static/orbit.svg" alt=""><button type="button" aria-label="${t('Закрити','Close')}">${icon('M5 5L19 19M5 19L19 5')}</button></div>
      <h2 id="scan-heading" aria-live="polite">${t('Моє обличчя','My face')}</h2>
      ${draft.features?`<div class="scan-current">
        ${patch?`<label><input type="checkbox" class="scan-keep" aria-describedby="scan-storage" ${remember?'checked':''}>
          <span>${t('Зберігати це обличчя в цьому браузері','Keep this face in this browser')}</span></label>
          <p class="scan-policy" role="status" id="scan-storage"></p>`:
          `<p class="scan-policy">${restoreFailed?
            t('Не вдалося відкрити локальне фото. Зміна образу збереже ваш вибір.','Could not open your local photo. Changing your look will keep your preference.'):
            t('У цьому браузері є лише риси обличчя й рухи.','Only facial proportions and motion are available in this browser.')}</p>`}
        <button type="button" class="pm-done">${t('Готово','Done')}</button>
        <button type="button" class="pm-replace">${t('Нове сканування','New scan')}</button>
        <button type="button" class="pm-forget">${t('Прибрати сканування','Remove scan')}</button>
      </div>`:''}
      <div class="scan-new" ${draft.features?'hidden':''}>
        <div class="scan-about">
          <p>${t('Тримайте телефон на рівні очей. Поверніться до світла. Перевірте три ракурси перед перенесенням рис на 3D-модель.',
            'Hold the phone at eye level and face the light. Review three angles before mapping your face to the 3D model.')}</p>
          <div class="scan-policy">${icon('M12 3l8 3v5c0 5-4 9-8 11-4-2-8-6-8-11V6zM8.5 12l2.4 2.4 4.6-5')}
            <span>${t('Кадри, текстура й точки залишаються на пристрої. Після збереження інші бачитимуть риси й рухи. Оригінал GLB не містить вашого фото.',
            'Frames, texture and landmarks stay on your device. Saving shares proportions and motion. The original GLB excludes your photo.')}</span></div>
        </div>
        <div class="scan-actions">
          <label><input type="checkbox" class="scan-own"><span>${t('Це моє обличчя. Мені є 18 років. Погоджуюся на локальну обробку.','This is my face. I am 18 or older and agree to on-device processing.')}</span></label>
          <label><input type="checkbox" class="scan-remember"><span>${t('Після збереження профілю показувати мені фото на персонажі в цьому браузері','Keep showing my photo on the character in this browser after I save my profile')}</span></label>
          <input hidden class="scan-file" type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/avif,video/*">
          <output role="status"></output>
          <button type="button" disabled class="scan-start">${icon('M3 6h4l2-3h6l2 3h4v14H3z M16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0')}${t('Сканувати камерою','Scan with camera')}</button>
          <button type="button" disabled class="pm-pick" aria-describedby="scan-file-note">${t('Вибрати фото або відео','Choose photo or video')}</button>
          <small id="scan-file-note">${t('Відео від 1,2 с. Для міміки візьмемо перші 3 с.','Motion uses up to 3 s of a video at least 1.2 s long.')}</small>
        </div>
      </div>
      <div class="scan-live" hidden>
        <div class="scan-stages" aria-hidden="true">${angles.map(x=>`<span>${x}</span>`).join('')}</div>
        <div class="scan-orbit">
          <video playsinline muted autoplay disablepictureinpicture aria-hidden="true"></video>
          <canvas class="scan-points" width="480" height="600" aria-hidden="true"></canvas>
          <svg viewBox="0 0 240 300" aria-hidden="true">
            <ellipse class="scan-track" cx="120" cy="150" rx="114" ry="144" pathLength="100"/>
            <ellipse class="scan-fill" cx="120" cy="150" rx="114" ry="144" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/>
            <path class="scan-mark" d="M98 150l15 15 30-32"/>
          </svg>
          <div class="scan-arrow" aria-hidden="true">${icon('M3 12h18m-7-7 7 7-7 7')}</div>
        </div>
        <div class="scan-note" role="status" aria-live="polite"></div>
        <button type="button" class="scan-stop">${t('Скасувати','Cancel')}</button>
      </div>
      <div class="scan-review" hidden>
        <div class="scan-angles" role="group" aria-label="${t('Ракурси','Angles')}">${angles.map(x=>
          `<button type="button" class="scan-angle"><img alt="" draggable="false"><span>${x}</span></button>`).join('')}</div>
        <p id="scan-review-note">${t('Торкніться ракурсу, щоб збільшити. Перевірте очі та контур обличчя.','Tap an angle to enlarge it. Check the eyes and facial contour.')}</p>
        <button type="button" class="scan-apply">${icon('M4 12l5 5L20 6')}${t('Накласти на персонажа','Apply to character')}</button>
        <button type="button" class="scan-retake">${icon('M4 10a8 8 0 1 1 1 6M4 4v6h6')}${t('Зняти ще раз','Retake')}</button>
        <button type="button" class="scan-cancel">${t('Скасувати','Cancel')}</button>
      </div>`;
    document.body.append(modal);
    const pick=modal.querySelector('.pm-pick'), own=modal.querySelector('.scan-own');
    const file=modal.querySelector('.scan-file'), output=modal.querySelector('output');
    const local=modal.querySelector('.scan-remember'), forget=modal.querySelector('.pm-forget');
    const close=()=>{stopCapture();modal.close();};
    const current=modal.querySelector('.scan-current');
    if(current) {
      const keep=current.querySelector('.scan-keep');
      if(keep) {
        const describe=()=>{
          current.querySelector('#scan-storage').textContent=keep.checked?
            t('Після збереження профілю фото буде видно вам у цьому браузері. Інші бачитимуть риси й рухи.',
              'After you save your profile, only you will see this photo in this browser. Others will see facial proportions and motion.'):
            t('Після збереження профілю браузер видалить локальне фото. Риси й рухи залишаться.',
              'Saving your profile will remove the local photo. Facial proportions and motion will stay.');
        };
        keep.onchange=describe;
        describe();
      }
      current.querySelector('.pm-done').onclick=()=>{if(keep)remember=keep.checked;close();};
      current.querySelector('.pm-replace').onclick=()=>{
        current.hidden=true;
        modal.querySelector('.scan-new').hidden=false;
        modal.querySelector('h2').textContent=t('Нове сканування','New scan');
        own.focus();
      };
    }
    modal.querySelector('button').onclick=close;
    modal.onclose=()=>{
      stopCapture();
      if(!editor.hidden&&!disposed)animate();
      modal.remove();
      syncButtons();
    };
    modal.oncancel=stopCapture;
    modal.onclick=e=>{
      if(e.target!==modal)return;
      const bounds=modal.getBoundingClientRect();
      if(e.clientX<bounds.left||e.clientX>bounds.right||e.clientY<bounds.top||e.clientY>bounds.bottom)close();
    };
    if(forget)forget.onclick=()=>{
      setFace(null);remember=false;guestView=false;
      draft.face=draft.jaw=0;
      delete draft.features;delete draft.contour;
      if(draft.emotes) {
        delete draft.emotes;delete draft.gesture;
        if(draft.motion===5)draft.motion=0;
      }
      compose();build();close();
      state.textContent=t('Збережіть профіль, щоб видалити текстуру.','Save your profile to remove the texture.');
    };
    const start=modal.querySelector('.scan-start'), chooser=modal.querySelector('.scan-new');
    const live=modal.querySelector('.scan-live'), video=live.querySelector('video');
    const stages=live.querySelectorAll('.scan-stages span'), hint=live.querySelector('.scan-note');
    const fill=live.querySelector('.scan-fill'), cancel=live.querySelector('.scan-stop');
    const review=modal.querySelector('.scan-review');
    const views=Array.from(review.querySelectorAll('.scan-angle'));
    const accept=review.querySelector('.scan-apply'), retake=review.querySelector('.scan-retake');
    review.querySelector('.scan-cancel').onclick=close;
    function enlarge(index) {
      views.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)));
    }
    views.forEach((button,i)=>button.onclick=()=>enlarge(i));
    // Until Apply, the running job owns the thumbnails. No frame or choice
    // alters the previous draft, and no data outlives a cancellation.
    async function reviewFrames(urls,signal) {
      try {
        signal.throwIfAborted();
        if(urls.length!==views.length || urls.some(url=>!url.startsWith('blob:')))throw Error('decode');
        release();
        live.hidden=true;
        review.hidden=false;
        modal.querySelector('h2').textContent=t('Перевірте ракурси','Review your angles');
        modal.scrollTop=0;
        enlarge(0);
        views.forEach((button,i)=>button.querySelector('img').src=urls[i]);
        accept.disabled=false;
        retake.disabled=false;
        views[0].focus({preventScroll:true});
        return await new Promise((resolve,reject)=>{
          const cancel=()=>reject(signal.reason);
          const choose=apply=>{
            signal.removeEventListener('abort',cancel);
            accept.disabled=retake.disabled=true;
            resolve(apply);
          };
          signal.addEventListener('abort',cancel,{once:true});
          accept.onclick=()=>choose(true);
          retake.onclick=()=>choose(false);
        });
      } finally {
        accept.onclick=retake.onclick=null;
        review.hidden=true;
        views.forEach(button=>button.querySelector('img').removeAttribute('src'));
        urls.forEach(url=>URL.revokeObjectURL(url));
      }
    }
    const instructions=t(['Дивіться прямо','Поверніть голову трохи ліворуч','Поверніть голову трохи праворуч','Створюємо портрет'],
      ['Look straight ahead','Turn your head slightly left','Turn your head slightly right','Creating your portrait']);
    const tips={
      permission:t('Дозвольте доступ до камери','Allow camera access'),
      ready:t('Готуємо сканер на пристрої…','Preparing the on-device scanner…'),
      level:t('Тримайте голову рівно','Keep your head level'),
      center:t('Помістіть обличчя в овал','Center your face in the oval'),
      missing:t('Обличчя має бути повністю в кадрі','Keep your whole face in view'),
      closer:t('Наблизьтесь до камери','Move closer'),
      farther:t('Трохи віддаліться','Move back slightly'),
      neutral:t('Відкрийте очі й розслабте обличчя','Open your eyes and relax your face'),
      less:t('Трохи поверніться до центру','Turn back a little'),
      dim:t('Спробуйте більше світла','Find more light'),
      bright:t('Відійдіть від прямого світла','Step out of direct light'),
      uneven:t('Поверніться обличчям до світла','Face the light to soften shadows'),
      blur:t('Протріть камеру й зачекайте на фокус','Clean the lens and let it focus'),
      eyes:t('Відкрийте очі й погляньте в камеру','Open your eyes and look at the lens'),
      one:t('У кадрі має бути одне обличчя','Keep only your face in the frame'),
      return:t('Обличчя зникло з кадру. Починаємо знову.','Face lost. Let’s start again.'),
      interrupted:t('Зйомку зупинено. Спробуйте знову.','Capture stopped. Try again.'),
      steady:t('Тримайте телефон нерухомо','Hold the phone steady'),
      still:t('Затримайтесь на мить','Hold still for a moment'),
      processing:t('Камеру вимкнено','Camera off')
    };
    const cameraAvailable=!!navigator.mediaDevices?.getUserMedia&&window.isSecureContext;
    if(!cameraAvailable) {
      start.hidden=true;
      output.textContent=t('Камера недоступна. Виберіть фото або відео.','Camera unavailable. Choose a photo or video.');
    }
    const mesh=modal.querySelector('.scan-points');
    const pen=mesh.getContext('2d');
    // Match the scanner’s central 4:5 crop. Only the preview is mirrored.
    function points(frame,w,h){
      if(!pen)return;
      pen.clearRect(0,0,mesh.width,mesh.height);
      if(!frame)return;
      pen.fillStyle='rgba(171,255,234,.78)';
      pen.beginPath();
      for(const [x,y] of frame){
        const u=mesh.width*x/w,v=mesh.height*y/h;
        pen.moveTo(u+1.65,v);
        pen.arc(u,v,1.65,0,Math.PI*2);
      }
      pen.fill();
    }
    function release(){
      points();
      if(!video.srcObject)return;
      video.srcObject.getTracks().forEach(track=>track.stop());
      video.srcObject=null;
    }
    let restartNoticeUntil=0;
    function guide(step,code,fraction=0) {
      if(step===3)release();
      if(code==='return')restartNoticeUntil=performance.now()+2100;
      else if(code==='missing'&&performance.now()<restartNoticeUntil)code='return';
      else if(code!=='missing')restartNoticeUntil=0;
      live.dataset.step=String(step);
      const turning=code==='turn'&&step>0&&step<3;
      const adjusting=!turning&&!['ready','permission','processing','still'].includes(code);
      live.dataset.guide=turning?'turn':adjusting?'adjust':code==='still'?'hold':'wait';
      const label=instructions[step];
      const tip=code==='turn'?(turning?t('Повільно, за стрілкою','Turn slowly toward the arrow'):
        t('Погляньте прямо в камеру','Face the camera')):tips[code]||tips.center;
      if(hint.textContent!==tip)hint.textContent=tip;
      if(modal.querySelector('h2').textContent!==label)modal.querySelector('h2').textContent=label;
      stages.forEach((badge,i)=>badge.dataset.phase=i<step?'done':i===step?'now':'');
      fill.setAttribute('stroke-dashoffset',String(100*(1-(step+fraction)/3)));
    }
    own.onchange=()=>{pick.disabled=start.disabled=!own.checked;};
    pick.onclick=()=>capture?close():file.click();
    start.onclick=()=>{if(cameraAvailable)run(null);};
    file.onchange=()=>{
      const source=file.files[0];
      file.value='';
      if(source)run(source);
    };
    async function run(source) {
      if(capture||!own.checked||!modal.open||chooser.hidden||document.hidden)return;
      const job=capture=new AbortController(),signal=job.signal;
      const label=pick.textContent,title=modal.querySelector('h2');
      const origTitle=title.textContent;
      own.disabled=local.disabled=start.disabled=true;
      if(forget)forget.disabled=true;
      syncButtons();
      let timer;
      function reset(message) {
        if(capture!==job)return;
        capture=null;
        job.abort();
        own.disabled=local.disabled=start.disabled=false;
        if(forget)forget.disabled=false;
        chooser.hidden=false;
        live.hidden=true;
        title.textContent=origTitle;
        pick.textContent=label;
        output.textContent=message;
        syncButtons();
        if(!source)start.focus();
      }
      try {
        if(!source) {
          chooser.hidden=true;
          live.hidden=false;
          modal.scrollTop=0;
          guide(0,'permission');
          cancel.focus({preventScroll:true});
          cancel.onclick=()=>reset('');
          document.addEventListener('visibilitychange',()=>{if(document.hidden)close();},{signal});
          timer=setTimeout(()=>reset(t('Час вичерпано. Спробуйте ще раз.','Session expired. Try again.')),75000);
          signal.addEventListener('abort',()=>{clearTimeout(timer);release();},{once:true});
          const stream=await navigator.mediaDevices.getUserMedia({audio:false,
            video:{facingMode:'user',width:{ideal:960},height:{ideal:1280}}});
          // Browser permission prompts can finish after cancellation or navigation.
          if(signal.aborted||!modal.open||document.hidden) {
            stream.getTracks().forEach(track=>track.stop());
            return;
          }
          video.srcObject=stream;
          stream.getVideoTracks()[0].addEventListener('ended',()=>reset(t('Камера вимкнулася. Спробуйте ще раз.','Camera stopped. Try again.')),{signal});
          guide(0,'ready');
          await video.play();
        } else {
          pick.textContent=t('Скасувати','Cancel');
          output.textContent=t('Готуємо сканер на пристрої…','Preparing on this device…');
        }
        const api=await import(versioned('/static/portrait-scan.js'));
        signal.throwIfAborted();
        const result=source?await api.scan(source,draft.model,versioned,signal,(i,n)=>{
          output.textContent=(n===1?t('Визначаємо риси…','Mapping your face…'):t('Зчитуємо міміку','Reading expressions')+' · '+i+' / '+n);
        }):await api.guidedScan(video,draft.model,versioned,signal,guide,points);
        if(!source) {
          clearTimeout(timer);
          if(Number.isInteger(result.pointCount)){
            modal.querySelector('#scan-review-note').textContent=result.pointCount+
              t(' точок · 3 ракурси. Торкніться фото й перевірте очі, губи та контур.',
                ' points · 3 angles. Tap a photo to check your eyes, lips and face outline.');
          }
          const apply=await reviewFrames(result.previews||[],signal);
          signal.throwIfAborted();
          if(!apply) {
            reset('');
            return run(null);
          }
          live.hidden=false;
          guide(3,'processing');
        }
        signal.throwIfAborted();
        const next=await api.openPatch(result.patch);
        if(signal.aborted||!modal.open){next.image.close();return;}
        setFace(next);guestView=false;
        remember=local.checked;
        if(!result.settings.emotes&&draft.emotes) {
          delete draft.emotes; delete draft.gesture;
          if(draft.motion===5)draft.motion=0;
        }
        delete draft.contour;
        Object.assign(draft,result.settings,{frame:2,angle:0});
        // The close-up is fixed above the stage. A dance can take the head
        // completely out of that frame. Video scans retain their own motion.
        if(fullBody(draft.motion))draft.motion=0;
        shapePage='features';
        tab=posterOnly?'cast':draft.emotes?'motion':'shape';
        paused=false;
        capture=null;
        job.abort();
        // Keep feedback in the controls. The stage status covers the face.
        state.textContent='';
        compose();build();
        modal.close();
      } catch(error) {
        if(capture!==job)return;
        reset(({
          NotAllowedError:t('Доступ до камери закритий. Дозвольте його в браузері або виберіть фото.','Allow camera access in your browser or choose a photo.'),
          NotFoundError:t('Камери не знайдено. Виберіть фото.','No camera found. Choose a photo.'),
          NotReadableError:t('Камера зайнята. Закрийте інші застосунки й повторіть.','Camera busy. Close other apps and try again.'),
          interrupted:t('Зйомку зупинено. Спробуйте знову.','Capture stopped. Try again.'),
          many:t('У кадрі кілька людей. Потрібне лише ваше обличчя.','Only your face should be in the frame.'),
          blur:t('Обличчя розмите. Виберіть чіткіший кадр.','Face out of focus. Choose sharper footage.'),
          dim:t('Обличчя в тіні. Виберіть світліший кадр.','Face too dark. Choose a brighter shot.'),
          bright:t('Обличчя пересвічене. Виберіть кадр без відблисків.','Face overexposed. Choose a shot without glare.'),
          uneven:t('Виберіть кадр з рівномірним освітленням обличчя.','Choose a shot with even lighting on your face.'),
          eyes:t('Виберіть кадр з відкритими очима.','Choose a shot with your eyes open.'),
          missing:t('Обличчя не видно. Спробуйте інший ракурс.','No face found. Try another angle.'),
          close:t('Наблизьте обличчя до камери.','Move closer to the camera.'),
          angle:t('Дивіться прямо в камеру.','Look directly at the camera.'),
          size:t('Фото до 18 МБ, відео до 120 МБ.','Use a photo up to 18 MB or a video up to 120 MB.'),
          short:t('Відео має тривати від 1,2 с.','Use at least 1.2 seconds of video.'),
          decode:t('Спробуйте фото JPEG або відео MP4.','Try a JPEG photo or MP4 video.')
        })[error.name==='Error'?error.message:error.name]||t('Сканер недоступний. Перевірте зв’язок або оновіть браузер.','Scanner unavailable. Check your connection or update your browser.'));
      }
    }
    viewer?.suspend(true);
    modal.showModal();
  }


  // The preview, including any local likeness, exists only while the sheet is
  // open. A separate tap on the download link is required to keep the PNG.
  if(editor){
    const shutter=find('.pm-shutter');
    shutter.onclick=async e=>{
      e.stopPropagation();
      if(!loaded||busy||capture||privateMode||posterOnly||disposed)return;
      const token=epoch,model=draft.model,frame=draft.frame;
      const dialog=document.createElement('dialog');
      dialog.className='pm-proof';
      dialog.setAttribute('aria-label',t('Три ракурси у 4К','Three angles in 4K'));
      dialog.innerHTML=`<header><strong>${t('Три ракурси','Three angles')}</strong>
        <button type="button" aria-label="${t('Закрити','Close')}">${icon('M6 6l12 12M6 18 18 6')}</button></header>
        <div><output role="status">${t('Готую кадр у 4К…','Rendering in 4K…')}</output></div>
        <footer><small>${t('Лише на цьому пристрої','Only on this device')}</small>
          <a hidden>${t('Зберегти PNG','Save PNG')}</a></footer>`;
      let url;
      const done=()=>{if(dialog.open)dialog.close();};
      dialog.querySelector('button').onclick=done;
      dialog.addEventListener('click',e=>{if(e.target===dialog)done();});
      window.addEventListener('pagehide',done,{once:true});
      dialog.onclose=()=>{
        window.removeEventListener('pagehide',done);
        if(url)URL.revokeObjectURL(url);
        dialog.remove();
        if(!disposed&&token===epoch)animate();
      };
      document.body.append(dialog);
      dialog.showModal();
      viewer.suspend(true);
      const output=dialog.querySelector('output');
      try{
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve())));
        if(!dialog.open||disposed||token!==epoch||editor.hidden)return done();
        const blob=await viewer.still(frame);
        if(!dialog.open||disposed||token!==epoch||editor.hidden)return done();
        const img=new Image();
        img.alt=t('Образ із трьох ракурсів','Look from three angles');
        img.src=url=URL.createObjectURL(blob);
        await img.decode();
        if(!dialog.open)return;
        output.replaceWith(img);
        const link=dialog.querySelector('a');
        link.href=url;
        link.download='Orysa-'+model+'-4K.png';
        link.hidden=false;
        dialog.querySelector('small').textContent='3840 × 2160 · '+t('На пристрій','On device');
      }catch{
        output.textContent=t('Не вдалося створити кадр. Закрийте зайві вкладки й повторіть.','Could not render this shot. Close other tabs and retry.');
      }
    };
  }

  function downloadModel() {
    if(privateMode||!loaded)return;
    const slug={15:'marta',16:'solomiia',17:'denys',25:'maksym'}[draft.model];
    if(!slug)return;
    const link=document.createElement('a');
    link.href=versioned('/static/models/'+slug+'.glb');
    link.download=slug+'.glb';
    document.body.append(link);
    link.click();
    link.remove();
  }
  editor.addEventListener('click',e=>{
    if(busy) return;
    const b=e.target.closest('button');
    if(!b || b.matches('.pm-import, .pm-scan, [data-guide]')) return;
    if(capture && b.closest('.pm-panel, .pm-reset'))stopCapture();
    if(privateMode) {
      if(b.classList.contains('pm-reset')){
        Object.assign(draft,{frame:0,angle:0,light:1,scene:0,motion:0,look:0});
        if(draft.partner)draft.partnerLook=0;
        delete draft.fit;delete draft.partnerFit;
        paused=false;
      } else if(b.closest('.pm-local-controls,.pm-camera')&&
                ['frame','light','scene','look','partnerLook','motion'].includes(b.dataset.key)) {
        if(b.dataset.key==='motion')paused=false;
        if(b.dataset.key==='look')delete draft.fit;
        if(b.dataset.key==='partnerLook')delete draft.partnerFit;
        draft[b.dataset.key]=Number(b.dataset.value);
      } else return;
      compose();syncButtons();return;
    }
    if(b.dataset.view) {
      if(!loaded)return;
      if(!patch){
        if(restoreFailed&&draft.features&&b.dataset.view==='local'){
          guestView=false;
          restorePatch=restoreLocalFace();
          return load();
        }
        return;
      }
      // Preview only. Never change the saved draft or the local consent choice.
      guestView=b.dataset.view==='guest';
      if(!guestView&&!fittedPatch)return load();
      applyPortrait();
      syncButtons();
      return;
    }
    if(b.hasAttribute('data-switch-cast')){tab='cast';build();return;}
    // Keep keyboard navigation on the selected item when a subpanel is replaced.
    const rebuildAt=selector=>{
      build();
      if(!e.detail)options.querySelector(selector)?.focus({preventScroll:true});
    };
    if(b.dataset.movegroup){movementPage=b.dataset.movegroup;rebuildAt('[data-movegroup][aria-pressed=true]');return;}
    if(b.dataset.subface){shapePage=b.dataset.subface;rebuildAt('[data-subface][aria-pressed=true]');return;}
    if(b.hasAttribute('data-faces')){facePage=Number(b.dataset.faces);rebuildAt(".pm-dots [aria-pressed=true]");return;}
    if(b.dataset.layer){dyeLayer=b.dataset.layer;rebuildAt("[data-layer]");return;}
    if(b.dataset.rack){
      category=b.dataset.rack;
      draft.frame=category==='hairStyle'?2:category==='topStyle'?1:0;
      compose();rebuildAt('[data-rack][aria-pressed=true]');return;
    }
    if(b.hasAttribute('data-set')){
      const value=Number(b.dataset.set);
      const look=lookPreset(value,draft.model);
      if(look)applySet(look);
      return;
    }
    if(b.dataset.outfit){
      if(b.dataset.outfit==='store')localOutfit(draft);
      else if(b.dataset.outfit==='clear')localOutfit(null);
      else {const look=localOutfit();if(look)applySet(look);}
      build();return;
    }
    if(b.classList.contains('pm-joints'))return setJoints(!showJoints);
    if(b.classList.contains('pm-glb'))return downloadModel();
    if(b.classList.contains('pm-scene-reset')) {
      draft.scene=saved.scene;
      draft.light=saved.light;
      compose();syncButtons();
      return;
    }
    if(b.dataset.tab){
      if(tab===b.dataset.tab)return;
      tab=b.dataset.tab;
      if(tab==='motion')movementPage=motionPageFor(draft.motion);
      if(tab==='shape')facePage=Math.max(0,Math.floor(((draft.emotion||0)-1)/4));
      if(!reduced.matches) {
        options.animate([{opacity:.22,transform:'translateY(6px)'},{opacity:1,transform:'none'}],{duration:240,easing:'ease-out'});
      }
      build();
      return;
    }
    if(b.classList.contains('pm-reset')){
      const reload=!loaded || draft.model!==saved.model || (initialPatch && initialPatch.num!==saved.model);
      draft={...saved};normalizeDraft();paused=false;guestView=false;
      sessionLooks.clear();dyeLayer='tone';movementPage=motionPageFor(draft.motion);
      facePage=Math.max(0,Math.floor(((draft.emotion||0)-1)/4));
      setFace(initialPatch);remember=!!patch;state.textContent='';
      if(reload)load();else compose();
      build();return;
    }
    const key=b.dataset.key;
    if(!key) return;
    if(key==='motion'){
      paused=false;manualPlay=true;
      if(fullBody(+b.dataset.value))draft.frame=0;
    }
    if(key==='model' && draft.model===+b.dataset.value) {
      if(!loaded && !fig.hasAttribute('aria-busy'))load();
      return;
    }
    if(key==='model'){
      const current=readStyle(draft),target=Number(b.dataset.value);
      sessionLooks.set(draft.model,current);
      const next=readStyle(sessionLooks.get(target)||{});
      // Try a shared garment on any character without copying incompatible
      // legacy rig-specific items. The destination keeps its own hair and
      // other pieces unless a full matching collection is being tried on.
      if(sharedTops[current.topStyle]){
        if(matchesPreset(draft,current.topStyle))Object.assign(next,lookPreset(current.topStyle,target));
        else Object.assign(next,{topStyle:current.topStyle,tone:current.tone,upper:0});
      }
      Object.assign(draft,next);
      dyeLayer='tone';
    }
    if(key==='tone')dye(draft,+b.dataset.value);
    else {
      draft[key]=+b.dataset.value;
      if(key==='upper'&&!layered(draft))draft.tone=0;
      if(key==='hairStyle'||key==='emotion')draft.frame=2;
      if(key==='topStyle'){draft.frame=1;draft.tone=0;draft.upper=0;}
      if(key==='bottomStyle'||key==='shoeStyle')draft.frame=0;
    }
    if (key==='model') {
      normalizeDraft();
      draft.angle=0;
      draft.frame=0;
      load();
      if(tab==='style')build();
      centerChoice();
    }
    else compose();
    if(key==='topStyle'){dyeLayer='tone';rebuildAt('[data-key=topStyle][aria-pressed=true]');}
    if(key==='motion'&&movementPage==='own')motionControls();
    syncButtons();
  });
  options.oninput=e=>{
    if(!e.target.dataset.range||busy) return;
    draft[e.target.dataset.range]=+e.target.value;
    e.target.nextElementSibling.textContent=e.target.value;
    applyPortrait();
  };
  async function save(active) {
    if (privateMode || busy || (!loaded && active)) return;
    busy=true;
    editor.querySelector('.pm-panel').inert=true;
    const config=active?{...draft,active:1}:{...saved,active:0};
    if(config.motion!==5 || !active) {
      if(config.motion===5)config.motion=0;
      delete config.gesture;delete config.emotes;
    }
    if(!active){delete config.features;delete config.contour;}
    state.textContent=t('Зберігаємо…','Saving…');
    try {
      const response=await postJson('/model/save',{settings:config,revision:Number(editor.dataset.revision)});
      if(!response.ok) throw Error();
      if(ownerKey&&(saved.features||config.features)){
        try{
          const api=await import(versioned('/static/portrait-scan.js'));
          const local=active&&remember&&patch;
          const data=local?{num:patch.num,x:patch.x,y:patch.y,w:patch.w,h:patch.h,blob:patch.blob}:null;
          // A failed restore is not consent to erase the previous scan.
          const preserve=!!config.features&&!patch&&restoreFailed;
          await api.saveFace(ownerKey,Number(editor.dataset.revision)+1,data,{preserve});
        } catch {
          window.alert(t('Профіль збережено. Не вдалося оновити локальне фото. Щоб видалити його, очистьте дані сайту в цьому браузері.',
                         'Profile saved. Could not update the local photo. To remove it, clear site data in this browser.'));
        }
      }
      showProfile();
    } catch(error) {
      state.textContent=error.rejected?error.message:t('Оновіть сторінку, щоб перевірити збереження.','Refresh to check the saved model.');
      busy=false;editor.querySelector('.pm-panel').inert=false;syncButtons();
    }
  }
  // Sign-in can return to an account that already has its own scan. Carry
  // only editable guest controls. Never read face data or consent from storage.
  const stash='orysa:pending-portrait';
  const ranges={light:[0,2],motion:[0,23],scene:[0,2],frame:[0,2],
    angle:[-180,180],body:[-10,10],jaw:[-10,10],face:[-10,10],tone:[0,6],hair:[0,4]};
  function guestLook(value) {
    // An older session can carry an ID higher than today's largest model.
    if(!Number.isInteger(value?.model))return null;
    const look={model:studioModelId(value.model)};
    if(!studioRoster.includes(look.model))return null;
    for(const [key,[low,high]] of Object.entries(ranges)) {
      const n=value?.[key];
      if(!Number.isInteger(n)||n<low||n>high)return null;
      look[key]=n;
    }
    for(const field of ['upper','lower']){
      const id=value[field];
      look[field]=Number.isInteger(id)&&id>=0&&id<=3?id:0;
    }
    for(const field of ['emotion',...(wardrobeModels.includes(look.model)?parts:[])]){
      const id=value[field];
      if(Number.isInteger(id)&&id>=0&&id<=(field==='emotion'?20:['hairStyle','bottomStyle'].includes(field)?3:2))look[field]=id;
    }
    if(look.motion===5) {
      const clip=value.gesture;
      if(!Array.isArray(clip)||clip.length!==96||
         !clip.every(v=>Number.isInteger(v)&&Math.abs(v)<=100))return null;
      look.gesture=clip;
    }
    return look;
  }
  if(location.hash==='#draft') {
    try {
      const raw=sessionStorage.getItem(stash);
      if(raw) {
        sessionStorage.removeItem(stash);
        const pending=guestLook(JSON.parse(raw));
        if(pending) {
          if(pending.gesture)delete draft.emotes;
          Object.assign(draft,pending);
          normalizeDraft();
        }
      }
    } catch { /* Invalid or unavailable storage leaves the saved profile intact. */ }
  }
  if(auth) {
    editor.querySelector('.pm-save').onclick=()=>save(true);
    editor.querySelector('.pm-remove')?.addEventListener('click',()=>save(false));
  } else editor.querySelector('.pm-save').onclick=()=>{
    try { sessionStorage.setItem(stash,JSON.stringify(guestLook(draft))); } catch {}
  };
  build();compose();
  const resumeSelection=mine && !look && location.hash!=='#draft' && !openOnLoad;
  if(mine && (location.hash==='#mine' || (collection?.active && resumeSelection)))startMine();
  else {
    load();
    // A slow account read may arrive after the catalogue fallback. Only
    // resume on an untouched editor. Never interrupt an edit or explicit link.
    if(resumeSelection && !collection && pendingCollection){
      const guard=new AbortController();
      for(const type of ['pointerdown','keydown','click','input','studiohidden'])
        editor.addEventListener(type,()=>guard.abort(),{capture:true,signal:guard.signal});
      pendingCollection.then(data=>{
        const untouched=!guard.signal.aborted;
        guard.abort();
        if(untouched && data?.active && !editor.hidden && !disposed && !privateMode && !busy && !capture)
          startMine();
      });
    }
  }
  }
  const profile=document.getElementById('world-room');
  const standalone=document.getElementById('portrait-editor');
  const key=(profile||standalone)?.dataset.scan;
  if(standalone && !key && location.hash==='#mine') {
    if(!document.querySelector('meta[name="csrf-token"]')) {
      location.replace('/login#mine');
      return;
    }
    // Signed-in accounts without eligibility must never cycle through login.
    const note=document.createElement('p');
    note.className='pm-unavailable';
    note.textContent=t('«Мої 3D» доступні для особистих акаунтів від 18 років.','My 3D is available for personal accounts aged 18 and over.');
    const back=document.createElement('a');
    back.href='/model';
    back.textContent=t('Відкрити каталог','View catalog');
    note.append(back);
    standalone.replaceChildren(note);
    return;
  }
  function start() {
    if(profile) mount(null,profile);
    else if(standalone) mount(standalone,null);
  }
  if(key&&/^[1-9]\d*$/.test(key)) {
    wardrobeItems=profile?JSON.parse(profile.dataset.collection||'{}').items||[]:
      JSON.parse(standalone.dataset.wardrobe||'[]');
    profile?.addEventListener('wardrobe-purchase',e=>{wardrobeItems=e.detail;});
    // A direct runway link can finish fitting before the cover mounts.
    // Keep only committed local changes during the initial shelf read.
    let committed;
    const rememberOutfit=event=>{committed=event.detail;};
    profile?.addEventListener('personal-saved',rememberOutfit);
    // Local storage may be blocked or slow. The public profile must still work.
    pendingCollection=localStore().then(store=>store.listAvatars(key)).catch(()=>null);
    prepareOwner(profile);
    Promise.race([
      pendingCollection,
      new Promise(resolve=>setTimeout(()=>resolve(null),5000))
    ]).then(data=>{
      profile?.removeEventListener('personal-saved',rememberOutfit);
      collection=data;
      if(committed && data?.active?.id===committed.id &&
         (data.active.partner||'')===(committed.partner||'')) {
        collection={...data,active:{...committed}};
      }
      start();
    });
  } else {
    prepareOwner(profile);
    start();
  }
})();
