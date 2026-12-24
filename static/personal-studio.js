// An owner-only shelf. Nothing here calls the public profile save endpoint.
import {listAvatars, addAvatars, removeAvatar, setActive, syncAvatar, clearAccount} from './personal-account.js?v=3';
import {readAvatars} from './personal-import.js?v=2';

export function personalPanel({root,owner,t,icon,choose,exit,profile,edit,readClip}) {
  const panel=document.createElement('section');
  panel.className='pm-personal';
  panel.setAttribute('aria-label',t('Мої 3D','My 3D'));
  panel.hidden=true;
  const buttons=(key,values)=>values.map((v,i)=>`<button type="button" data-key="${key}" data-value="${i}">${v}</button>`).join('');
  const group=(key,label,values)=>`<div class="pm-local-row"><span>${label}</span><div role="group" aria-label="${label}">${buttons(key,values)}</div></div>`;
  const del=t('Видалити модель із браузера','Delete from browser');
  const outfits=t(['Оригінал','Стріт','Денім','Спорт'],['Original','Street','Denim','Sport']);
  const addTitle=t('Додати з файлу','Add from file');
  const moves=t(['Дихання','Хода','Спокій','Кивок','Погляд','Мій жест','Привіт','Усмішка',
                 'Хіп-хоп','Сальса','Помах','Вітання','Стійка','Крок','Сісти'],
                ['Breathe','Walk','Still','Nod','Glance','My move','Say hi','Smile',
                 'Hip-hop','Salsa','Wave','Greeting','Idle','Step','Sit down']);
  const groups=[
    [t('Спокій','Basics'),[0,2,12,1,13,14]],
    [t('Жести','Gestures'),[3,4,7,6,10,11]],
    [t('Танці','Dance'),[8,9]],
    [t('Свій рух','Custom'),[5]]
  ];
  const duoTitle=t('Удвох','Duo');
  const privateLabel=t('Лише я','Only me');
  const lock=icon('M6 10h12v11H6zM8 10V7a4 4 0 0 1 8 0v3');
  const wardrobeRow=key=>`<div class="pm-local-row">
    <span></span>
    <div class="pm-local-fixed" hidden>${lock}${t('Вбудований одяг','Fixed outfit')}</div>
    <div role="group">${buttons(key,outfits)}</div>
  </div>`;
  panel.innerHTML=`
    <div class="pm-local-files">
      <button type="button" class="pm-catalog" aria-label="${t('Каталог','Catalog')}">${icon('M15 5 8 12l7 7')}<span>${t('Каталог','Catalog')}</span></button>
      <input type="file" multiple hidden accept=".glb,.zip,model/gltf-binary,application/zip">
      <div class="pm-local-list" role="group" aria-label="${t('Мої моделі','My models')}"></div>
      <button type="button" class="pm-add" aria-label="${addTitle}" title="${addTitle}">${icon('M12 5v14M5 12h14')}<span>${addTitle}</span></button>
      <button type="button" class="pm-together" aria-label="${duoTitle}" title="${duoTitle}">${icon('M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12.5 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M16 3a4 4 0 0 1 0 8M18 14q4 1 4 6')}</button>
      <button type="button" class="pm-erase" title="${del}" aria-label="${del}">${icon('M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7')}</button>
    </div>
    <div class="pm-local-controls">
      <div class="pm-local-tabs" role="group" aria-label="${t('Редактор','Editor')}">
        <button type="button" data-section="outfit">${t('Гардероб','Wardrobe')}</button>
        <button type="button" data-section="move">${t('Рух','Motion')}</button>
        <button type="button" data-section="scene">${t('Сцена','Scene')}</button>
        <button type="button" data-section="devices">${t('Пристрої','Devices')}</button>
      </div>
      <div class="pm-local-scroll">
      <div data-pane="devices" hidden>
        <strong class="pm-sync-label"></strong>
        <div class="pm-sync-actions">
          <button type="button" class="pm-sync-upload">${icon('M12 16V4m-5 5 5-5 5 5M4 15v5h16v-5')}<span></span></button>
          <button type="button" class="pm-sync-remove">${t('Видалити копію','Remove copy')}</button>
        </div>
      </div>
      <div data-pane="outfit">
        ${wardrobeRow('look')}${wardrobeRow('partnerLook')}
        <button type="button" class="pm-change-model" hidden>${t('Вибрати модель із каталогу','Choose a catalog model')}${icon('m9 5 7 7-7 7')}</button>
      </div>
      <div data-pane="move" hidden>
        <div class="pm-motion-types" role="group" aria-label="${t('Категорія руху','Motion category')}">
          ${groups.map(([name],i)=>`<button type="button" data-kind="${i}">${name}</button>`).join('')}
        </div>
        ${groups.map(([name,ids],i)=>`<div class="pm-sequences" data-kind-panel="${i}" role="group" aria-label="${name}" hidden>
          ${ids.map(id=>`<button type="button" data-key="motion" data-value="${id}">${moves[id]}</button>`).join('')}
          ${i===3?`<input type="file" hidden accept="video/*"><button type="button" class="pm-movie">${icon('M12 5v14M5 12h14')}${t('Вибрати відео','Choose video')}</button>`:''}
        </div>`).join('')}
      </div>
      <div data-pane="scene" hidden>
        ${group('scene',t('Фон','Scene'),t(['Лофт','Зала','Місто'],['Loft','Hall','City']))}
        ${group('light',t('Світло','Light'),t(['День','Захід','Неон'],['Day','Sunset','Neon']))}
      </div>
      <output class="pm-local-hint" role="status"></output>
      </div>
    </div>
    <output class="pm-import-hint" role="status" hidden></output>
    <div class="pm-local-actions">
      <button type="button" class="pm-pin"></button>
      <button type="button" class="pm-unpin">${t('Прибрати з профілю','Hide on profile')}</button>
    </div>`;
  root.append(panel);
  const find=s=>panel.querySelector(s);
  const picker=find('input'),add=find('.pm-add'),list=find('.pm-local-list'),duo=find('.pm-together');
  let hint=find('.pm-local-hint');
  const erase=find('.pm-erase'),pin=find('.pm-pin'),clear=find('.pm-unpin');
  const upload=find('.pm-sync-upload'),remove=find('.pm-sync-remove'),status=find('.pm-sync-label');
  const movie=find('.pm-movie'),video=find('[accept="video/*"]');
  const outfitPane=find('[data-pane=outfit]');
  const wardrobe=[...outfitPane.querySelectorAll('.pm-local-row')];
  const changeModel=find('.pm-change-model');
  const motionPane=find('[data-pane=move]');
  const scroll=find('.pm-local-scroll'),types=find('.pm-motion-types');
  const tabs=[...types.querySelectorAll('[data-kind]')];
  const grids=[...motionPane.querySelectorAll('[data-kind-panel]')];
  const moveButtons=[...motionPane.querySelectorAll('[data-key=motion]')];
  let kind=0,lastMotion,available=[];
  const category=motion=>groups.findIndex(([,ids])=>ids.includes(motion));
  function filterMotion(next,announce=false) {
    kind=next;
    for(const [i,tab] of tabs.entries()){
      tab.setAttribute('aria-pressed',String(i===next));
      grids[i].hidden=i!==next;
    }
    if(section!=='move')return;
    scroll.scrollTop=0;
    if(announce)hint.textContent=next===3 ?
      t('До 120 МБ · перші 3 с обробляються на пристрої','Up to 120 MiB · first 3 s processed on device'):
      available.length===1?t('Для цієї моделі доступна лише статична поза.','This model supports a still pose only.'):
      category(config?.motion)!==next&&config?t('Обрано · ','Selected · ')+moves[config.motion]:'';
  }
  tabs.forEach((tab,i)=>tab.onclick=()=>filterMotion(i,true));
  function capabilities(draft,ids){
    available=ids;
    for(const b of moveButtons){
      const id=Number(b.dataset.value);
      b.hidden=!ids.includes(id)||(id===5&&!draft.gesture);
    }
    for(const [i,tab] of tabs.entries()){
      tab.hidden=!groups[i][1].some(id=>ids.includes(id));
      grids[i].dataset.count=grids[i].querySelectorAll('button:not([hidden])').length;
    }
    types.hidden=tabs.filter(tab=>!tab.hidden).length<2;
    if(!ids.includes(draft.motion)||(draft.motion===5&&!draft.gesture))return ids.includes(0)?0:2;
    if(draft.motion!==lastMotion||tabs[kind].hidden)filterMotion(category(draft.motion),true);
    lastMotion=draft.motion;
  }
  let shelf,current='',partner='',config,writing=false,job,section='outfit',receipt='';
  const looks=new Map(),drafts=new Map(),canDress=new Map();
  const privacy=t('За замовчуванням моделі зберігаються лише тут.','Models stay on this device by default.');
  const formats=t('Виберіть GLB від Orysa до 8 МіБ або ZIP до 64 МіБ.','Choose an Orysa GLB up to 8 MiB or ZIP up to 64 MiB.');
  const item=id=>shelf.items.find(a=>a.id===id);
  const key=(a,b)=>a+':'+(b||'');
  const isSynced=()=>!!current && shelf.account?.active?.id===current;
  function devices() {
    const account=shelf.account;
    if(section==='devices') {
      pin.textContent=t('До профілю','Back to profile');
      pin.disabled=false;
    }
    const same=isSynced(),busy=!account||!!partner||config?.motion===5;
    status.textContent=!account?t('Немає зв’язку з акаунтом','Account unavailable'):
      account.active?t('В акаунті · ','In account · ')+account.name:t('Лише на цьому пристрої','Only on this device');
    remove.hidden=!account?.active;
    upload.disabled=busy||!ready||!current;
    upload.querySelector('span').textContent=same?t('Оновити на пристроях','Update on devices'):
      account?.active?t('Замінити модель','Replace model'):t('Зберегти в акаунті','Save to account');
    if(section!=='devices')return;
    if(receipt){hint.textContent=receipt;return;}
    hint.textContent=!account?t('Перевір з’єднання та онови сторінку.','Check your connection and reload.'):
      partner?t('Для синхронізації вибери одну модель.','Select a single model to sync.'):
      config?.motion===5?t('«Мій жест» залишається тут. Вибери інший рух.','My move stays here. Choose another motion.'):
      t('Одна приватна модель з одягом і рухом на сервері Orysa. Видно лише тобі.','One private model with its outfit and motion on Orysa. Only you can see it.');
  }
  let ready=false;
  function updatePin(draft) {
    pin.disabled=!ready||!current;
    const following=isSynced()&&!partner&&draft.motion!==5&&(shelf.following||!shelf.active);
    pin.textContent=following?t('Зберегти на пристроях','Save on devices'):
        shelf.active?.id===current&&(shelf.active.partner||'')===partner?t('Зберегти вигляд','Save view'):
        t('Показати в моєму профілі','Show on my profile');
    clear.textContent=shelf.following?t('Сховати тут','Hide here'):t('Прибрати з профілю','Hide on profile');
  }
  function show(next) {
    section=next;
    scroll.scrollTop=0;
    receipt='';
    if(config)updatePin(config);
    for(const b of panel.querySelectorAll('[data-section]'))b.setAttribute('aria-pressed',String(b.dataset.section===next));
    for(const pane of panel.querySelectorAll('[data-pane]'))pane.hidden=pane.dataset.pane!==next;
    if(!current)return;
    if(next==='devices'){devices();return;}
    if(next==='move'){
      filterMotion(category(config?.motion)<0?0:category(config.motion),true);
      return;
    }
    if(next==='outfit'&&!canChangeOutfits()) {
      hint.textContent=t('Для примірки потрібна модель з окремими речами.','Try on clothes with a model that has separate garments.');
      return;
    }
    if(next==='outfit'&&shelf.active?.id===current&&(shelf.active.partner||'')===partner) {
      const link=document.createElement('a');
      link.href=document.getElementById('world-room')?'#wardrobe':'/me?tab=wardrobe';
      link.textContent=t('Скласти свій комплект','Build an outfit');
      hint.replaceChildren(link);
      return;
    }
    if(next==='outfit'){
      hint.textContent=t('Збережи образ, щоб приміряти речі окремо.','Save this look to try individual items.');
      return;
    }
    if(current)hint.textContent=partner?t('Щоб залишити одного, торкніться імені.','Tap a name to show one person.'):
      isSynced()?t('Приватна копія в акаунті','Private account copy'):t('Лише на цьому пристрої','Only on this device');
  }
  function canChangeOutfits(){
    return [current,partner].some(id=>id&&canDress.get(id)!==false);
  }
  // An outfit follows the person if they swap sides or leave a pair.
  function applyLooks(view,id,partner,source) {
    for(const [person,key,fit] of [[id,'look','fit'],[partner,'partnerLook','partnerFit']]) {
      if(!source.has(person))continue;
      const value=source.get(person);
      view[key]=value.look;
      if(value.fit)view[fit]=value.fit;
      else delete view[fit];
    }
  }
  function remember() {
    if(!config?.id)return;
    looks.set(config.id,{look:config.look||0,fit:config.fit});
    if(config.partner)looks.set(config.partner,{look:config.partnerLook||0,fit:config.partnerFit});
    drafts.set(key(config.id,config.partner),{...config});
  }
  function display(id,other='',imported=false) {
    remember();
    current=id;partner=other;
    const empty=!current;
    panel.classList.toggle('is-empty',empty);
    hint=find(empty?'.pm-import-hint':'.pm-local-hint');
    find('.pm-import-hint').hidden=!empty;
    lastMotion=undefined;
    erase.hidden=empty||!!partner||!!item(current)?.remote;
    find('.pm-local-controls').hidden=empty;
    find('.pm-local-actions').hidden=empty;
    hint.textContent=empty?formats+' '+privacy:privacy;
    clear.hidden=!shelf.active;
    duo.hidden=shelf.items.length<2;
    duo.setAttribute('aria-pressed',String(!!partner));
    const active=shelf.active;
    const pinned=active?.id===id&&(active.partner||'')===other;
    list.replaceChildren();
    for(const entry of shelf.items) {
      const button=document.createElement('button');
      button.type='button';
      button.innerHTML=lock;
      const label=document.createElement('span');
      label.textContent=entry.name;
      button.append(label);
      button.title=entry.name+' · '+privateLabel;
      button.setAttribute('aria-label',button.title);
      if(shelf.account?.active?.id===entry.id)button.classList.add('has-account');
      button.setAttribute('aria-pressed',String(entry.id===id||entry.id===partner));
      if(active?.id===entry.id||active?.partner===entry.id) {
        button.classList.add('is-pinned');
        button.setAttribute('aria-label',button.title+t(' · у профілі',' · on profile'));
      }
      button.onclick=()=>{
        if(writing||(!partner&&current===entry.id))return;
        if(partner&&entry.id!==current&&entry.id!==partner)display(current,entry.id);
        else display(entry.id);
        list.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
      };
      list.append(button);
    }
    const selected=list.querySelector('[aria-pressed=true]');
    if(selected)list.scrollLeft=selected.offsetLeft+(selected.offsetWidth-list.clientWidth)/2;
    [id,other].forEach((who,i)=>{
      const row=wardrobe[i],name=item(who)?.name||'';
      row.hidden=!who;
      row.firstElementChild.textContent=name;
      row.firstElementChild.title=name;
      row.lastElementChild.setAttribute('aria-label',name);
    });
    changeModel.hidden=true;
    const view={...(drafts.get(key(id,other))||(pinned?active:null))};
    view.look??=(imported&&other?1:0);
    if(other)view.partnerLook??=(imported?2:0);
    else {delete view.partnerLook;delete view.partnerFit;}
    applyLooks(view,id,other,looks);
    show(section);
    choose(id,other,view);
  }
  async function change(action) {
    if(writing)return;
    writing=true;
    panel.inert=true;
    panel.setAttribute('aria-busy','true');
    try {
      await action();
    } catch(e) {
      hint.textContent=e.code==='session'?t('Увійди знову й повтори.','Sign in again and retry.'):
        e.code==='sync'?t('Не вдалося синхронізувати. Перевір з’єднання.','Could not sync. Check your connection.'):
        e.code==='rate'?t('Спробуй за хвилину.','Try again in a minute.'):
        e.code==='space'?t('На сервері бракує місця.','Server storage is full.'):
        e.name==='QuotaExceededError'?t('Бракує вільного місця.','Not enough storage.'):
        e.code==='limit'?t('До 8 моделей. Видаліть зайву й повторіть.','Up to 8 models. Remove one and retry.'):
        e.code==='unsupported'?t('Розпакуйте ZIP та виберіть GLB з папки Mobile.','Unzip and select GLBs from Mobile.'):
        e.code==='size'?formats:
        e.code==='invalid'?t('Виберіть сумісний GLB або ZIP від Orysa.','Select a compatible Orysa GLB or ZIP.'):
        e.code==='stale'?t('Образ змінився в іншій вкладці. Оновіть сторінку.','Outfit changed in another tab. Reload the page.'):
        e.code==='missing'?t('Модель видалено. Оновіть сторінку.','Model removed. Refresh the page.'):
        t('Сховище браузера недоступне.','Browser storage unavailable.');
    } finally {
      panel.inert=false;
      panel.removeAttribute('aria-busy');
      writing=false;
    }
  }
  duo.onclick=()=>{
    if(!writing)display(current,partner?'':shelf.items.find(i=>i.id!==current)?.id);
  };
  for(const b of panel.querySelectorAll('[data-section]'))b.onclick=()=>show(b.dataset.section);
  add.onclick=()=>picker.click();
  picker.onchange=()=>{
    const files=Array.from(picker.files);
    picker.value='';
    if(!files.length)return;
    change(async()=>{
      hint.textContent=t('Перевіряємо файли…','Checking files…');
      const entries=await readAvatars(files);
      const ids=[...new Set(await addAvatars(owner,entries))];
      shelf=await listAvatars(owner);
      section='outfit';
      display(ids[0],ids.length===2?ids[1]:'',true);
    });
  };
  upload.onclick=()=>change(async()=>{
    if(upload.disabled||!current||config?.id!==current||config.partner||!shelf.account)return;
    if(shelf.account.active&&!isSynced()&&!window.confirm(t(
      'Замінити приватну модель в акаунті на всіх пристроях? Локальні файли залишаться.',
      'Replace the private account model on all devices? Local files will stay.')))return;
    hint.textContent=t('Зберігаємо приватну копію…','Saving a private copy…');
    await syncAvatar(owner,config,shelf.active,shelf.account.revision);
    shelf=await listAvatars(owner);
    display(current);
    hint.textContent=receipt=t('Збережено. Відкрий свій профіль на іншому пристрої.','Saved. Open your profile on another device.');
  });
  remove.onclick=()=>change(async()=>{
    if(!shelf.account?.active||!window.confirm(t(
      'Видалити копію з акаунта Orysa? Моделі, додані з файлів, залишаться у своїх браузерах.',
      'Delete the Orysa account copy? Imported models will remain in their browsers.')))return;
    await clearAccount(owner,shelf.account.revision);
    shelf=await listAvatars(owner);
    display(shelf.active?.id||shelf.items[0]?.id||'',shelf.active?.partner);
    hint.textContent=receipt=t('Копію з акаунта видалено.','Account copy deleted.');
  });
  erase.onclick=()=>{
    const name=item(current)?.name;
    if(partner||!name||!window.confirm(t(`Видалити «${name}» з цього браузера?`,`Delete “${name}” from this browser?`)))return;
    change(async()=>{
      await removeAvatar(owner,current);
      if(shelf.active?.id===current||shelf.active?.partner===current)return profile();
      shelf=await listAvatars(owner);
      display(shelf.active?.id||shelf.items[0]?.id||'',shelf.active?.partner);
      looks.forEach((_,id)=>{if(!item(id))looks.delete(id);});
      drafts.forEach((v,k)=>{if(!item(v.id)||(v.partner&&!item(v.partner)))drafts.delete(k);});
    });
  };
  clear.onclick=()=>change(async()=>{
    await setActive(owner,null,shelf.active);
    profile();
  });
  pin.onclick=()=>change(async()=>{
    if(section==='devices'){profile();return;}
    if(!current||pin.disabled||config?.id!==current||config.partner!==partner)return;
    await setActive(owner,config,shelf.active);
    profile();
  });
  movie.onclick=()=>video.click();
  video.onchange=async()=>{
    const file=video.files[0];
    video.value='';
    if(!file||job)return;
    const request=job=new AbortController();
    const original=config;
    hint.textContent=t('Зчитуємо рух…','Reading motion…');
    movie.disabled=true;
    try {
      const samples=await readClip(file,request.signal);
      if(request===job && config===original) {
        edit(samples);
        hint.textContent=t('Мій жест · збережено лише на пристрої','My move · local only');
      }
    } catch {
      if(request===job && config===original)hint.textContent=t('Спробуйте чітке відео обличчя від 1,2 с.','Try a clear face video of at least 1.2 s.');
    } finally {if(request===job){job=null;movie.disabled=false;}}
  };
  function stop() {
    job?.abort();
    job=null;movie.disabled=false;
  }
  changeModel.onclick=find('.pm-catalog').onclick=()=>{
    if(writing)return;
    stop();remember();
    panel.hidden=true;
    exit();
  };
  return {
    stop,
    outfits({active,changes}) {
      // A pinned person can also occur in a solo draft or on the other
      // side of a pair. Match by id and leave everyone else's draft alone.
      shelf.active={...active};
      for(const [id,value] of changes)looks.set(id,value);
      for(const view of [...drafts.values(),config]) {
        if(!view)continue;
        applyLooks(view,view.id,view.partner,changes);
      }
    },
    open(data) {
      shelf=data;
      if(!item(current))current='';
      if(!item(partner))partner='';
      panel.hidden=false;
      if(current)display(current,partner);
      else if(shelf.active)display(shelf.active.id,shelf.active.partner);
      else display(shelf.items[0]?.id||'');
      (list.querySelector('[aria-pressed=true]')||add).focus({preventScroll:true});
    },
    sync(draft,loaded,dressable,canPerform=false,supportedMotions) {
      if(config!==draft)stop();
      config=draft;
      ready=loaded;
      if(!current)return;
      outfitPane.inert=motionPane.inert=!loaded;
      const previouslyChangeable=canChangeOutfits();
      wardrobe.forEach((row,i)=>{
        const custom=!!draft[i?'partnerFit':'fit'];
        row.classList.toggle('has-fit',custom);
        if(loaded) {
          const id=i?partner:current;
          if(!id)return;
          if(!canDress.has(id))canDress.set(id,dressable?.(i)!==false);
          const supported=canDress.get(id);
          row.lastElementChild.hidden=!supported;
          row.querySelector('.pm-local-fixed').hidden=supported;
        }
        const label=row.firstElementChild;
        label.title=label.textContent+(custom?t(' · Мій комплект',' · Custom outfit'):'');
      });
      changeModel.hidden=!loaded||canChangeOutfits();
      if(loaded&&previouslyChangeable&&!canChangeOutfits()&&section==='outfit')show(section);
      updatePin(draft);
      devices();
      if(loaded)return capabilities(draft,supportedMotions||moves.map((_,i)=>i).filter(id=>id<8||canPerform));
    }
  };
}
