// The editor and the public profile mount the same actor. No images are uploaded.
(() => {
  const editor=document.getElementById('portrait-editor');
  const profile=document.getElementById('world-room');
  if (!editor && !profile) return;
  const uk=document.documentElement.lang==='uk';
  const t=(a,b)=>uk?a:b;
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  const inline=!!profile;
  const preview=profile?.dataset.previewModel==='3';
  const saved=preview ? {model:3,light:1,scene:0,frame:1,motion:0,angle:0} :
    JSON.parse(editor?.dataset.settings || profile?.dataset.portrait || 'null');
  const owner=profile?.querySelector('.loft-owner');
  const active=!!saved?.active;
  if (owner) {
    const open=document.createElement('a');
    open.href='/model';
    open.className='pm-entry';
    open.innerHTML=`<img src="/static/orbit.svg" alt=""><span>${active?t('Моя 3D-модель','My 3D model'):t('Створити 3D-модель','Create a 3D model')}</span><b aria-hidden="true"></b>`;
    owner.before(open);
    const summary=owner.querySelector('[data-edit-profile]');
    summary.append(document.createTextNode(t('Редагувати','Edit')));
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
  if (!saved) return;
  let exporting=false;
  let draft={...saved}, viewer, epoch=0, busy=false, loaded=false, paused=false, tab='cast';
  const auth=!!document.querySelector('meta[name="csrf-token"]');
  const params=new URLSearchParams(location.search);
  const look=Number(params.get('look'));
  if (editor && Number.isInteger(look) && look>0 && look<8) {
    draft.model=look;
    draft.tone=0;
    draft.hair=0;
  }
  const coatKeys=studioCoats.map(c=>c[0]);
  const palette=['','#27242e','#565666','#b59ae1','#f5e5ce','#ab4b45','#438e95'];
  const hair=['','#281e25','#915037','#dbb880','#805593'];
  const models=['','Mila','Noah','Leo','Kai','Zoe','Eli',t('Софія','Sofia')];
  const tones=t(['Оригінал','Чорний','Графіт','Лаванда','Айворі','Гранат','Бірюза'],
                ['Original','Black','Graphite','Lavender','Ivory','Garnet','Turquoise']);
  const hairLabels=t(['Оригінал','Темний','Мідний','Золотий','Сливовий'],
                     ['Original','Dark','Copper','Gold','Plum']);
  const frames=t(['На весь зріст','До пояса','Портрет'],['Full length','Waist up','Portrait']);
  const motions=t(['Дихання','Хода','Без руху'],['Breathing','Walk','Still']);
  const names={cast:t('Основа','Base'),shape:t('Риси','Shape'),style:t('Стиль','Style'),scene:t('Сцена','Scene')};
  const icon=path=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  const wrap=document.createElement('div');
  wrap.className='pm-set';
  wrap.innerHTML=`<div class="pm-land"></div><div class="pm-plane">
    <div class="pm-figure"><img alt="" draggable="false"></div></div>
    <div class="pm-touch" role="slider" aria-label="${t('Обертання моделі','Rotate model')}" tabindex="0"
       aria-valuemin="-180" aria-valuemax="180"></div>
    <button class="pm-play" type="button"></button>
    <output class="pm-state" role="status"></output>`;
  if(inline) {
    if (preview) {
      profile.classList.add('pm-preview');
      const badge=document.createElement('span');
      badge.className='pm-badge';
      badge.textContent=t('Примірка · лише ви','Preview · only you');
      wrap.append(badge);
    } else profile.classList.add('pm-active');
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
      <div class="pm-camera">${frames.map((f,i)=>`<button data-key="frame" data-value="${i}">${f}</button>`).join('')}</div>
    </div>
    <section class="pm-panel">
      <div class="pm-brand"><img src="/static/orbit.svg" alt="">Orysa</div>
      <div class="pm-ident"><div><small>${t('3D-ОБКЛАДИНКА','3D COVER')}</small><h2></h2></div>
        <a class="pm-source"></a></div>
      <div class="pm-tabs">${Object.keys(names).map(key=>`<button data-tab="${key}">${names[key]}</button>`).join('')}</div>
      <div class="pm-options"></div>
      <div class="pm-commit">
      ${auth?`<button type="button" class="pm-save">${t('Зберегти в профілі','Save to profile')}</button>`:
      `<a class="pm-save" href="/login#model">${t('Увійти й зберегти','Sign in to save')}</a>`}
      ${auth&&active?`<button class="pm-remove">${t('Повернути звичайну обкладинку','Restore regular cover')}</button>`:''}
      </div></section>`;
    editor.querySelector('.pm-back').href=editor.dataset.back;
    editor.querySelector('.pm-view').prepend(wrap);
  }
  const find=s=>wrap.querySelector(s);
  const fig=find('.pm-figure'), touch=find('.pm-touch'), state=find('.pm-state'), play=find('.pm-play');
  function animate() {
    const stopped=paused||draft.motion===2 ||reduced.matches;
    viewer?.suspend(stopped);
    viewer?.pose(draft.motion===1?'walk':stopped?'still':'idle');
    play.setAttribute('aria-label',stopped?t('Відтворити','Play'):t('Пауза','Pause'));
    play.hidden=reduced.matches || (inline && draft.motion===2);
    play.innerHTML=icon(stopped?'M7 4l12 8-12 8Z':'M9 5v14M15 5v14');
    wrap.classList.toggle('pm-static',stopped);
  }
  play.onclick=()=>{
    if(draft.motion===2) { draft.motion=0;paused=false; }
    else paused=!paused;
    animate();syncButtons();
  };
  reduced.addEventListener('change',animate);
  function turn(angle) {
    draft.angle=Math.round(angle);
    if(draft.angle>180||draft.angle< -180) draft.angle=((draft.angle+540)%360+360)%360-180;
    viewer?.turn(draft.angle*Math.PI/180);
    touch.setAttribute('aria-valuenow',draft.angle);
    touch.setAttribute('aria-valuetext',draft.angle+'°');
  }
  let finger=null;
  touch.onpointerdown=e=>{
    if (!e.isPrimary||e.button ||busy) return;
    touch.setPointerCapture(e.pointerId);
    finger={x:e.clientX,angle:draft.angle,id:e.pointerId};
  };
  touch.onpointermove=e=>{
    if(busy) return;
    if(finger && finger.id===e.pointerId) turn(finger.angle+(e.clientX-finger.x)*.67);
    else if(e.pointerType==='mouse') viewer?.gaze(e.offsetX/touch.clientWidth*2-1);
  };
  touch.onpointerleave=()=>viewer?.gaze(0);
  touch.onlostpointercapture=()=>{finger=null;};
  touch.ondblclick=()=>turn(0);
  touch.onkeydown=e=>{
    if(busy) return;
    const angle={ArrowLeft:draft.angle-10,ArrowRight:draft.angle+10,Home:0,End:180}[e.key];
    if(angle!==undefined) { e.preventDefault();turn(angle); }
  };
  function compose() {
    wrap.dataset.frame=draft.frame;
    wrap.dataset.scene=draft.scene;
    wrap.dataset.light=draft.light;
    viewer?.light(draft.light);
    viewer?.portrait(draft);
    turn(draft.angle);
    animate();
  }
  async function load() {
    const token=++epoch;
    loaded=false;
    fig.classList.remove('live');
    fig.querySelector('img').src=versioned('/static/runway-'+draft.model+'.webp');
    state.textContent=t('Завантаження 3D…','Loading 3D…');
    syncButtons();
    try {
      const module=await import(versioned('/static/runway-3d.js'));
      if (token!==epoch) return;
      viewer ||= module.viewer(assetV,{preview:inline});
      await viewer.select(fig,draft.model-1);
      if (token!==epoch) return;
      loaded=true;
      compose();
      state.textContent='';
      syncButtons();
    } catch {
      if (token!==epoch) return;
      viewer?.dispose();viewer=null;
      const retry=document.createElement('button');
      retry.textContent=t('Завантажити 3D знову','Reload 3D');
      retry.onclick=load;
      state.replaceChildren(retry);
    }
  }
  window.addEventListener('pagehide',e=>{if(!e.persisted) {epoch++;viewer?.dispose();}});
  function syncButtons() {
    if (!editor) return;
    editor.querySelectorAll('[data-key]').forEach(b=>b.setAttribute('aria-pressed',String(draft[b.dataset.key]===+b.dataset.value)));
    editor.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',String(tab===b.dataset.tab)));
    editor.querySelector('h2').textContent=models[draft.model];
    const link=editor.querySelector('.pm-source');
    const piece=coatKeys[draft.tone-1];
    link.href=draft.model===7?'/shop?'+(piece?'piece='+piece:'collection=sofia'):'/shop/runway?look='+draft.model;
    link.textContent=t('Речі образу','Shop look');
    const submit=editor.querySelector('button.pm-save');
    if(submit) submit.disabled=!loaded||busy;
    const download=editor.querySelector('.pm-glb');
    if(download) download.disabled=!loaded||busy||exporting;
  }
  if (inline) {
    const update=()=>{
      const inside=document.body.classList.contains('in-loft');
      wrap.dataset.frame=inside?0:saved.frame;
      if(preview && inside && !profile.dataset.classicReady) {
        const canvas=profile.querySelector('canvas[data-avatar-hero]');
        if(canvas) {
          profile.dataset.classicReady='true';
          initHeroAvatar(canvas,JSON.parse(canvas.getAttribute('data-avatar-3d')));
        }
      }
    };
    window.addEventListener('hashchange',update);
    compose();update();load().then(update);
    return;
  }
  const options=editor.querySelector('.pm-options');
  const buttons=(key,labels,colors)=>`<div class="pm-choices">${labels.map((label,i)=>
    `<button type="button" data-key="${key}" data-value="${i}" title="${label}" aria-label="${label}">${colors?`<i data-color="${colors[i]}"></i>`:label}</button>`).join('')}</div>`;
  const slider=(key,label)=>`<label class="pm-range">${label}<input type="range" min="-10" max="10" data-range="${key}" value="${draft[key]}"><output>${draft[key]}</output></label>`;
  function build() {
    if(tab==='cast') {
      options.innerHTML=`<div class="pm-roster">${[7,1,3,5,4,6,2].map(i=>
        `<button data-key="model" data-value="${i}"><span><img src="/static/runway-${i}.webp" alt="" loading="lazy"></span>${models[i]}</button>`).join('')}</div>
        <p>${t('Поверніть модель пальцем. Подвійний дотик повертає її в центр.','Drag to rotate. Double tap to face forward.')}</p>`;
    } else if(tab==='shape') {
      options.innerHTML=slider('face',t('Обличчя','Face'))+slider('jaw',t('Щелепа','Jaw'))+slider('body',t('Статура','Build'));
    } else if(tab==='style') {
      options.innerHTML=`<div class="pm-line">${t('Одяг','Clothes')}${buttons('tone',tones,palette)}</div>
      <div class="pm-line">${t('Волосся','Hair')}${buttons('hair',hairLabels,hair)}</div>
      <div class="pm-links"><button class="pm-glb" type="button" title="Blender · Unreal Engine">${t('Завантажити GLB','Download GLB')}</button>
      <a class="pm-garments" href="/avatar">${t('Одяг аватара','Avatar outfits')}</a></div>`;
      for (const i of options.querySelectorAll('[data-color]')) i.style.backgroundColor=i.dataset.color;
    } else {
      options.innerHTML=`<div class="pm-line">${t('Світло','Light')}${buttons('light',t(['День','Захід','Неон'],['Day','Sunset','Neon']))}</div>
      <div class="pm-line">${t('Місце','Place')}${buttons('scene',t(['Лофт','Зала','Місто'],['Loft','Hall','City']))}</div>
      <div class="pm-line">${t('Рух','Motion')}${buttons('motion',motions)}</div>`;
    }
    syncButtons();
    options.querySelector('.pm-roster [aria-pressed="true"]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  async function downloadModel() {
    if (!loaded || exporting) return;
    exporting=true;
    syncButtons();
    try {
      const snapshot=viewer.snapshot();
      const {exportModel}=await import(versioned('/static/model-export.js'));
      const blob=await exportModel(snapshot);
      const link=document.createElement('a');
      link.href=URL.createObjectURL(blob);
      link.download='Orysa-Model.glb';
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    } catch {
      state.textContent=t('Не вдалося підготувати GLB','Could not prepare the GLB');
    } finally { exporting=false;syncButtons(); }
  }
  editor.addEventListener('click',e=>{
    if(busy) return;
    const b=e.target.closest('button');
    if(!b) return;
    if(b.classList.contains('pm-glb'))return downloadModel();
    if(b.dataset.tab){tab=b.dataset.tab;build();return;}
    if(b.classList.contains('pm-reset')){
      const change=draft.model!==saved.model;
      draft={...saved};paused=false;compose();build();if(change)load();return;
    }
    const key=b.dataset.key;
    if(!key) return;
    if(key==='motion') paused=false;
    draft[key]=+b.dataset.value;
    if (key==='model') { draft.angle=0;load(); }
    else compose();
    syncButtons();
  });
  options.oninput=e=>{
    if(!e.target.dataset.range||busy) return;
    draft[e.target.dataset.range]=+e.target.value;
    e.target.nextElementSibling.textContent=e.target.value;
    viewer?.portrait(draft);
  };
  async function save(active) {
    if (busy || (!loaded && active)) return;
    busy=true;
    editor.querySelector('.pm-panel').inert=true;
    const config=active?{...draft,active:1}:{...saved,active:0};
    state.textContent=t('Зберігаємо…','Saving…');
    try {
      const response=await postJson('/model/save',{settings:config,revision:Number(editor.dataset.revision)});
      if(!response.ok) throw Error();
      location.replace(editor.dataset.back);
    } catch(error) {
      state.textContent=error.rejected?error.message:t('Оновіть сторінку, щоб перевірити збереження.','Refresh to check the saved model.');
      busy=false;editor.querySelector('.pm-panel').inert=false;syncButtons();
    }
  }
  const stash='orysa:pending-portrait';
  if(auth) {
    editor.querySelector('.pm-save').onclick=()=>save(true);
    editor.querySelector('.pm-remove')?.addEventListener('click',()=>save(false));
    try {
      const raw=sessionStorage.getItem(stash);
      if(raw && location.hash==='#draft'){
        const pending=JSON.parse(raw);
        if(Object.keys(saved).every(k=>Number.isInteger(pending[k]))&&pending.model>0&&pending.model<8)
          for (const k of Object.keys(saved)) draft[k]=pending[k];
        sessionStorage.removeItem(stash);
      }
    } catch {}
  } else editor.querySelector('.pm-save').onclick=()=>{
    try { sessionStorage.setItem(stash,JSON.stringify(draft)); } catch {}
  };
  build();compose();load();
})();
