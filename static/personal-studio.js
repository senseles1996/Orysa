// This shelf has no public save action. Only the explicit local selection
// changes what the account owner sees on this browser.
import {listAvatars, addAvatars, removeAvatar, setActive} from './personal-store.js';
import {readAvatars} from './personal-import.js';

export function personalPanel({root,owner,t,icon,choose,exit,profile}) {
  const panel=document.createElement('section');
  panel.className='pm-personal';
  panel.setAttribute('aria-label',t('Мої 3D','My 3D'));
  panel.hidden=true;
  const group=(key,label,values)=>`<div class="pm-local-row"><span>${label}</span><div role="group" aria-label="${label}">
      ${values.map((value,i)=>`<button type="button" data-key="${key}" data-value="${i}">${value}</button>`).join('')}
    </div></div>`;
  const del=t('Видалити модель із браузера','Delete from browser');
  panel.innerHTML=`
    <div class="pm-local-head">
      <button type="button" class="pm-catalog">${icon('M15 5 8 12l7 7')}${t('Каталог','Catalog')}</button>
      <span>${icon('M6 10h12v11H6zM8 10V7a4 4 0 0 1 8 0v3')}${t('Лише я','Only me')}</span>
      <button type="button" class="pm-erase" title="${del}" aria-label="${del}">${icon('M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7')}</button>
    </div>
    <div class="pm-local-files">
      <input type="file" multiple hidden accept=".glb,.zip,model/gltf-binary,application/zip">
      <button type="button" class="pm-add">${icon('M12 5v14M5 12h14')}<span></span></button>
      <div class="pm-local-list" role="group" aria-label="${t('Моделі з пристрою','Device models')}"></div>
    </div>
    <div class="pm-local-controls">
      ${group('scene',t('Фон','Scene'),t(['Лофт','Зала','Місто'],['Loft','Hall','City']))}
      ${group('light',t('Світло','Light'),t(['День','Захід','Неон'],['Day','Sunset','Neon']))}
    </div>
    <output class="pm-local-hint" role="status"></output>
    <div class="pm-local-actions">
      <button type="button" class="pm-pin"></button>
      <button type="button" class="pm-unpin">${t('Прибрати з профілю','Hide on profile')}</button>
    </div>`;
  root.append(panel);
  const find=s=>panel.querySelector(s);
  const picker=find('input'),add=find('.pm-add'),list=find('.pm-local-list');
  const hint=find('output'),erase=find('.pm-erase'),pin=find('.pm-pin'),clear=find('.pm-unpin');
  let shelf, current='', writing=false;
  const privacy=t('Моделі бачите тільки ви в цьому браузері.','Only you can see these models in this browser.');
  const formats=t('Виберіть модель Orysa у GLB до 8 МіБ або ZIP до 64 МіБ.','Choose an Orysa model in a GLB up to 8 MiB or ZIP up to 64 MiB.');
  function display(id) {
    current=id;
    const empty=!current;
    panel.classList.toggle('is-empty',empty);
    erase.hidden=empty;
    find('.pm-local-controls').hidden=empty;
    find('.pm-local-actions').hidden=empty;
    add.querySelector('span').textContent=empty?t('Додати з файлу','Add from file'):t('Додати','Add');
    hint.textContent=empty?formats+' '+privacy:privacy;
    clear.hidden=!shelf?.active;
    pin.textContent=shelf?.active?.id===id?t('Зберегти вигляд','Save view'):t('Показати в моєму профілі','Show on my profile');
    list.replaceChildren();
    for(const item of shelf?.items||[]) {
      const button=document.createElement('button');
      button.type='button';
      button.textContent=item.name;
      button.title=item.name;
      button.setAttribute('aria-pressed',String(item.id===id));
      if(shelf.active?.id===item.id) {
        button.className='is-pinned';
        button.setAttribute('aria-label',item.name+t(' · у профілі',' · on profile'));
      }
      button.onclick=()=>{
        if(writing||current===item.id)return;
        display(item.id);
        list.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
      };
      list.append(button);
    }
    const selected=list.querySelector('[aria-pressed=true]');
    if(selected)list.scrollLeft=selected.offsetLeft+(selected.offsetWidth-list.clientWidth)/2;
    choose(id,shelf?.active?.id===id?shelf.active:null);
  }
  async function change(action) {
    if(writing)return;
    writing=true;
    panel.inert=true;
    panel.setAttribute('aria-busy','true');
    try {
      await action();
    } catch(e) {
      hint.textContent=e.name==='QuotaExceededError'?t('Бракує вільного місця на пристрої.','Not enough storage on this device.'):
        e.code==='limit'?t('До 8 моделей. Видаліть зайву й повторіть.','Up to 8 models. Remove one and retry.'):
        e.code==='unsupported'?t('Розпакуйте ZIP та виберіть файли GLB з папки Mobile.','Unzip and select GLB files from Mobile.'):
        e.code==='size'?formats:
        e.code==='invalid'?t('Не вдалося прочитати файл. Виберіть модель GLB або ZIP від Orysa.','Select a compatible Orysa GLB or ZIP.'):
        e.code==='missing'?t('Модель видалено. Оновіть сторінку.','Model removed. Refresh the page.'):
        t('Сховище браузера недоступне. Спробуйте ще раз.','Browser storage unavailable. Try again.');
    } finally {
      panel.inert=false;
      panel.removeAttribute('aria-busy');
      writing=false;
    }
  }
  add.onclick=()=>picker.click();
  picker.onchange=()=>{
    const files=Array.from(picker.files);
    picker.value='';
    if(!files.length)return;
    change(async()=>{
      hint.textContent=t('Перевіряємо файли…','Checking files…');
      const entries=await readAvatars(files);
      const ids=await addAvatars(owner,entries);
      shelf=await listAvatars(owner);
      display(ids[0]);
    });
  };
  erase.onclick=()=>{
    const name=shelf.items.find(i=>i.id===current)?.name;
    if(!name||!window.confirm(t(`Видалити «${name}» з цього браузера?`,`Delete “${name}” from this browser?`)))return;
    change(async()=>{
      await removeAvatar(owner,current);
      const pinned=shelf.active?.id===current;
      if(pinned)return profile();
      shelf=await listAvatars(owner);
      display(shelf.active?.id||shelf.items[0]?.id||'');
    });
  };
  clear.onclick=()=>change(async()=>{
    await setActive(owner,null);
    profile();
  });
  let config;
  pin.onclick=()=>change(async()=>{
    if(!current||pin.disabled||config?.id!==current)return;
    await setActive(owner,config);
    profile();
  });
  find('.pm-catalog').onclick=()=>{
    if(writing)return;
    panel.hidden=true;
    exit();
  };
  return {
    open(data) {
      shelf=data;
      if(!shelf.items.some(item=>item.id===current))current='';
      panel.hidden=false;
      display(shelf.active?.id||current||shelf.items[0]?.id||'');
      (list.querySelector('[aria-pressed=true]')||add).focus({preventScroll:true});
    },
    sync(draft,loaded) {
      config=draft;
      pin.disabled=!loaded||!current;
    }
  };
}
