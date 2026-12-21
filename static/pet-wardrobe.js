// A pet supplies its portrait, artwork and renderer. Prices, progress,
// ownership and the saved selection always come from the account.
export function mountWardrobe({pet,art,dialog,node,t,panel,portrait,read,apply,leave,preview,busy,customCoat}){
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  const tiers={
    common:t('Звичайний','Common'),rare:t('Рідкісний','Rare'),
    epic:t('Епічний','Epic'),legendary:t('Легендарний','Legendary')
  };
  const stage=node('div','pet-stage',panel);
  const poster=node('div','pet-cover',stage);
  const clip=node('video','pet-loop',stage);
  clip.muted=clip.defaultMuted=clip.loop=clip.playsInline=true;
  clip.setAttribute('aria-hidden','true');
  clip.hidden=true;
  const front=node('div','pet-finish',stage);
  const mode=node('button','pet-mode',stage,'3D');
  const info=node('div','pet-identity',panel);
  const tier=node('small','',info);
  const name=node('h2','',info);
  const rail=node('div','pet-options',panel);
  rail.setAttribute('role','group');
  rail.setAttribute('aria-label',t('Образи','Outfits'));
  const hint=node('div','pet-condition',panel);
  const action=node('button','pet-action',panel);
  const announcement=node('div','pet-announcement',panel);
  announcement.setAttribute('role','status');
  const catalog=()=>read().wardrobes[pet];
  const label=i=>t(i.ua,i.en);
  let key=null,live=false;
  const choices=new Map();
  for(const item of catalog().items){
    const btn=node('button','pet-option',rail);
    btn.dataset.look=item.id;
    btn.style.setProperty('--sheet',art[item.id].sheet);
    btn.style.setProperty('--corner',art[item.id].corner);
    btn.onclick=()=>{
      if(busy())return;
      key=item.id;
      announcement.textContent='';
      draw();
    };
    choices.set(item.id,btn);
  }
  function stop(){
    clip.pause();
    clip.hidden=true;
    if(clip.hasAttribute('src')){
      clip.removeAttribute('src');
      clip.load();
    }
  }
  function media(){
    if(panel.hidden||!dialog.open||document.hidden||live||reduced.matches||!art[key]?.video){
      stop();return;
    }
    const src=art[key].video;
    if(clip.getAttribute('src')===src)return;
    stop();
    clip.src=src;
    clip.play().then(()=>{
      if(clip.getAttribute('src')===src)clip.hidden=false;
    }).catch(()=>{});
  }
  function draw(){
    if(panel.hidden)return;
    const {items,equipped}=catalog();
    const item=items.find(i=>i.id===key);
    const state=read();
    const current=key===equipped&&!(key==='natural'&&customCoat());
    panel.dataset.tier=item.tier;
    stage.dataset.look=key;
    stage.classList.toggle('in-3d',live);
    poster.style.setProperty('--sheet',art[key].sheet);
    poster.style.setProperty('--corner',art[key].corner);
    mode.textContent=live?t('Анімація','Artwork'):'3D';
    mode.setAttribute('aria-pressed',String(live));
    name.textContent=label(item);
    tier.textContent=tiers[item.tier];
    for(const i of items){
      const btn=choices.get(i.id);
      btn.setAttribute('aria-label',label(i)+(i.owned?'':t(' · примірка',' · preview')));
      btn.setAttribute('aria-pressed',String(key===i.id));
      btn.toggleAttribute('data-locked',!i.owned);
      btn.toggleAttribute('data-worn',equipped===i.id&&!(i.id==='natural'&&customCoat()));
    }
    action.disabled=item.owned&&current;
    if(item.owned){
      hint.textContent=live?t('Проведи, щоб обернути','Swipe to rotate'):t('У твоїй колекції','In your collection');
      action.textContent=current?t('Вдягнено ✓','Wearing ✓'):t('Вдягнути','Wear');
    }else if(item.price){
      hint.textContent=t('Тестові OC · без реальної оплати','Test OC · no real payments');
      action.textContent=t('Купити за ','Buy for ')+item.price+' OC';
    }else{
      hint.textContent=t('Пройдено кіл маршруту','Route laps completed')+'  '+state.journey.routes+' / '+item.routes;
      action.textContent=t('Перейти до ігор','Go to games');
    }
    media();
    preview(live,key);
  }
  action.onclick=()=>{
    if(busy())return;
    const item=catalog().items.find(i=>i.id===key);
    if(!item.owned&&!item.price){leave(true);return;}
    apply(item,announcement);
  };
  mode.onclick=()=>{
    if(busy())return;
    if(!live&&portrait.disabled){
      announcement.textContent=t('3D поки недоступне. Можна переглянути образ на обкладинці.','3D unavailable. Artwork is still available.');
      return;
    }
    live=!live;
    announcement.textContent='';
    if(live)stage.insertBefore(portrait,front);
    draw();
  };
  function available(){
    mode.hidden=portrait.disabled;
    if(mode.hidden&&live){live=false;draw();}
  }
  new MutationObserver(available).observe(portrait,{attributes:true,attributeFilter:['disabled']});
  available();
  document.addEventListener('visibilitychange',media);
  reduced.addEventListener('change',media);
  return {
    open(id){
      key=id||catalog().equipped;
      panel.hidden=false;
      announcement.textContent='';
      draw();
    },
    close(){
      panel.hidden=true;
      live=false;
      stop();
      preview(false);
    },
    draw
  };
}
