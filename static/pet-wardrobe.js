// A pet supplies its portrait, artwork and renderer. Prices, progress,
// ownership and the saved selection always come from the account.
export function mountWardrobe({pet,art,dialog,node,t,panel,portrait,read,apply,setGoal,leave,preview,busy}){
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
  const wish=node('button','pet-wish',stage);
  wish.onclick=()=>{
    if(!busy())setGoal(catalog().goal===key?'':key,announcement);
  };
  const info=node('div','pet-identity',panel);
  const tier=node('small','',info);
  const name=node('h2','',info);
  const catalog=()=>read().wardrobes[pet];
  const tabs=node('div','pet-collections',panel);
  const group=i=>i.kind||'outfit';
  const groups=new Map();
  for(const [kind,title] of [['outfit',t('Образи','Outfits')],['coat',t('Масті','Coats')]]){
    const items=catalog().items.filter(i=>group(i)===kind);
    if(!items.length)continue;
    const btn=node('button','',tabs,title+' · '+items.length);
    btn.onclick=()=>{
      if(busy()||btn.getAttribute('aria-pressed')==='true')return;
      const worn=items.find(i=>i.id===catalog().equipped);
      choices.get((worn||items[0]).id).click();
    };
    groups.set(kind,btn);
  }
  tabs.hidden=groups.size<2;
  const rail=node('div','pet-options',panel);
  rail.setAttribute('role','group');
  rail.setAttribute('aria-label',t('Образи','Outfits'));
  const hint=node('div','pet-condition',panel);
  const action=node('button','pet-action',panel);
  const announcement=node('div','pet-announcement',panel);
  announcement.setAttribute('role','status');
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
    const {items,equipped,goal}=catalog();
    const item=items.find(i=>i.id===key);
    const state=read();
    const current=key===equipped;
    const kind=group(item);
    for(const [k,btn] of groups)btn.setAttribute('aria-pressed',String(k===kind));
    rail.setAttribute('aria-label',groups.get(kind).textContent);
    panel.dataset.group=kind;
    panel.dataset.tier=item.tier;
    stage.dataset.look=key;
    stage.classList.toggle('in-3d',live);
    poster.style.setProperty('--sheet',art[key].sheet);
    poster.style.setProperty('--corner',art[key].corner);
    mode.textContent=live?(kind==='coat'?t('Фото','Photo'):t('Обкладинка','Artwork')):'3D';
    mode.setAttribute('aria-pressed',String(live));
    wish.hidden=item.owned;
    wish.setAttribute('aria-pressed',String(goal===key));
    wish.textContent=goal===key?t('✓ Моя ціль','✓ My goal'):t('＋ Ціль','＋ Goal');
    wish.setAttribute('aria-label',(goal===key?t('Скасувати ціль','Clear goal'):t('Обрати ціллю','Set goal'))+' · '+label(item));
    name.textContent=label(item);
    tier.textContent=tiers[item.tier];
    for(const i of items){
      const btn=choices.get(i.id);
      btn.hidden=group(i)!==kind;
      btn.setAttribute('aria-label',label(i)+(i.owned?'':t(' · примірка',' · preview')));
      btn.setAttribute('aria-pressed',String(key===i.id));
      btn.toggleAttribute('data-locked',!i.owned);
      btn.toggleAttribute('data-wish',goal===i.id);
      btn.toggleAttribute('data-worn',equipped===i.id);
    }
    action.disabled=item.owned&&current;
    if(item.owned){
      hint.textContent=live?t('Проведи, щоб обернути','Swipe to rotate'):t('У твоїй колекції','In your collection');
      action.textContent=current?t('Вдягнено ✓','Wearing ✓'):t('Вдягнути','Wear');
    }else if(item.routes>state.journey.routes){
      hint.textContent=item.price+' OC  ·  '+t('Кіл маршруту ','Route laps ')+state.journey.routes+' / '+item.routes;
      action.textContent=t('Перейти до ігор','Go to games');
    }else{
      const gap=item.price-state.balance;
      hint.textContent=gap>0?t('Бракує ','Need ')+gap+t(' OC · тестові монети',' OC · test coins'):
        t('Тестові OC · без реальної оплати','Test OC · no real payments');
      action.textContent=t('Купити за ','Buy for ')+item.price+' OC';
    }
    media();
    preview(live,key);
  }
  action.onclick=()=>{
    if(busy())return;
    const item=catalog().items.find(i=>i.id===key);
    if(!item.owned&&item.routes>read().journey.routes){leave(true);return;}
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
