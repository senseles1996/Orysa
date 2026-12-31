"use strict";
// Each account has its own station lists and eligible directory streams.
// Only the server can insert a private stream into the page catalog.
window.OrysaRadioLibrary=({air,add,glyph,icon,t,root,home,back,close,title,dial,anchor,
                           account,selected,choose,refresh,homeView,onHide,onDirectory})=>{
  const endpoint="/api/radio/library";
  const favorite=add(dial,"button","radio-favorite");
  const plus=add(close.parentNode,"button","radio-icon radio-add");
  glyph(plus,"plus",t("Створити добірку або запропонувати станцію","Create a mix or suggest a station"));
  close.before(plus);
  const pane=add(home,"section","radio-library");
  anchor.before(pane);
  const nav=add(pane,"div","radio-tabs");
  const info=add(pane,"div","radio-lib-status");
  info.setAttribute("role","status");
  const list=add(pane,"div","radio-lib-list");
  const editor=add(root,"form","radio-editor");
  const form=add(root,"form","radio-suggestion");
  editor.hidden=form.hidden=true;
  const choices={};
  let bookmarks=[],favorites=[],mixes=[],suggestions=[],tab="all",queue="",request=0,loaded=false,saving=false;
  let draft=[],editing="",confirmId="";
  const ordered=[...air.keys].sort((a,b)=>Number(air.stations[b].country==="UA")-Number(air.stations[a].country==="UA"));
  const ukrainian=ordered.filter(s=>air.stations[s].country==="UA");
  const label=id=>air.stations[id].name;
  // Hide only in this account's All list on this device. Do not change
  // the shared station registry, curated mixes or other listeners' queues.
  const hiddenKey="orysa:radio:hidden:v1:"+account;
  const hidden=new Set();
  try {
    const saved=JSON.parse(localStorage.getItem(hiddenKey));
    if(Array.isArray(saved))for(const id of saved)if(typeof id==="string"&&air.isLive(id))hidden.add(id);
  }catch{}
  if(hidden.size>=air.keys.length)hidden.clear();
  function setHidden(id,value){
    if(value&&hidden.size>=air.keys.length-1)return;
    if(value)hidden.add(id);else hidden.delete(id);
    try{localStorage.setItem(hiddenKey,JSON.stringify([...hidden]));}
    catch{info.textContent=t("Зміни діють до закриття сторінки.","Changes apply until this page closes.");}
    if(value)onHide(id,air.keys.find(key=>!hidden.has(key)));
    render();
    refresh();
  }
  function playable(ids){return ids.filter(id=>air.isLive(id));}
  function sequence(){
    if(queue==="favorites")return favorites;
    if(queue)return mixes.find(m=>m.id===queue)?.stations||[];
    return air.keys.filter(id=>!hidden.has(id));
  }
  function step(id,dir){
    const ids=sequence();
    if(!ids.length)return id;
    const at=ids.indexOf(id);
    return ids[at<0?(dir<0?ids.length-1:0):(at+dir+ids.length)%ids.length];
  }
  function changeTab(key){
    tab=key;
    confirmId="";
    info.textContent="";
    if(key==="all" || key==="favorites"){
      queue=key==="all"?"":"favorites";
    }
    render();
    refresh();
  }
  for(const [key,text] of [["all",t("Усі","All")],["favorites",t("Улюблені","Favorites")],["mixes",t("Мої","My mixes")]]){
    const item=add(nav,"button","radio-tab",text);
    item.dataset.tab=key;
    add(item,"span","radio-tab-count");
    item.onclick=()=>changeTab(key);
  }
  function buttonRow(parent,cls,station){
    const button=add(parent,"button",cls);
    button.dataset.station=station;
    const channel=air.stations[station];
    air.tint(button,station);
    const badge=add(button,"i","radio-signal");
    badge.innerHTML=icon("wave");
    const name=add(button,"span","radio-copy");
    add(name,"strong","",channel.name);
    add(name,"small","",channel.genre);
    return button;
  }
  function starred(el){
    return el.dataset.kind==="bookmark"?bookmarks.some(s=>s.id===el.dataset.id):favorites.includes(el.dataset.id);
  }
  function syncStar(el){
    el.disabled=!loaded||saving;
    const on=starred(el);
    if(el.getAttribute("aria-pressed")===String(on))return;
    glyph(el,el.classList.contains("radio-unfavorite")?"trash":"heart",(on?t("Вилучити з улюблених","Remove from favorites"):t("До улюблених","Add to favorites"))+" · "+el.dataset.name);
    el.setAttribute("aria-pressed",String(on));
  }
  function star(row,id,name,external=false){
    const el=add(row,"button","radio-star");
    if(tab==="favorites"&&list.contains(row))el.classList.add("radio-unfavorite");
    el.dataset.id=id;
    el.dataset.name=name;
    el.dataset.kind=external?"bookmark":"favorite";
    syncStar(el);
    el.onclick=()=>save({action:el.dataset.kind,station:id,name,value:!starred(el)});
    return el;
  }
  function directoryRow(parent,item,station){
    const row=add(parent,"div","radio-station-row");
    const button=add(row,"button","radio-row");
    const copy=add(button,"span","radio-copy");
    copy.dir="auto";
    const name=station?label(station):item.name;
    add(copy,"strong","",name);
    const eligible=!station&&item.playable===true;
    const hint=station||eligible?t("Зберегти й слухати","Save and listen"):t("Лише закладка · ефір недоступний","Bookmark only · stream unavailable");
    add(copy,"small","",hint);
    button.setAttribute("aria-label",name+" · "+hint);
    button.insertAdjacentHTML("beforeend",icon(station||eligible?"play":"plus"));
    const toggle=star(row,station||item.id,name,!station);
    if(eligible){
      const addStation=listen=>save({action:"directory",station:item.id},null,listen);
      toggle.onclick=()=>addStation(false);
      button.onclick=()=>{if(!toggle.disabled)addStation(true);};
      return;
    }
    button.onclick=()=>{
      if(toggle.disabled)return;
      if(station){
        homeView();
        changeTab("favorites");
      }
      if(!starred(toggle))save({action:toggle.dataset.kind,station:toggle.dataset.id,name,value:true});
      if(station)choose(station);
    };
  }
  function paint(){
    const id=selected(),liked=favorites.includes(id);
    if(favorite.getAttribute("aria-pressed")!==String(liked)){
      glyph(favorite,"heart",liked?t("Вилучити з улюблених","Remove from favorites"):t("До улюблених","Add to favorites"));
      favorite.setAttribute("aria-pressed",String(liked));
    }
    favorite.disabled=saving||!loaded;
    for(const el of root.querySelectorAll(".radio-star"))syncStar(el);
    for(const el of list.querySelectorAll(".radio-pick")){
      el.setAttribute("aria-pressed",String(el.dataset.station===id));
    }
    for(const row of list.querySelectorAll(".radio-mix"))row.classList.toggle("is-current",row.dataset.mix===queue);
  }
  function render(){
    list.replaceChildren();
    const counts={all:ordered.length-hidden.size,favorites:favorites.length+bookmarks.length,mixes:mixes.length};
    for(const el of nav.children){
      el.setAttribute("aria-pressed",String(el.dataset.tab===tab));
      el.lastElementChild.textContent=loaded||el.dataset.tab==="all"?String(counts[el.dataset.tab]):"";
    }
    if(tab==="mixes"){
      const create=add(list,"button","radio-lib-new",t("Створити добірку","Create mix"));
      create.insertAdjacentHTML("afterbegin",icon("plus"));
      create.onclick=()=>edit();
      for(const mix of mixes){
        const row=add(list,"div","radio-mix");
        row.dataset.mix=mix.id;
        const start=add(row,"button","radio-mix-play");
        start.disabled=!mix.stations.length;
        if(mix.stations.length)air.tint(start,mix.stations[0]);
        add(start,"i","radio-signal").innerHTML=icon("play");
        const summary=add(start,"span","radio-copy");
        add(summary,"strong","",mix.name);
        add(summary,"small","",mix.stations.map(label).join(" · ")||t("Вибери станції","Select stations"));
        start.onclick=()=>{
          queue=mix.id;
          choose(mix.stations[0]);
          root.scrollTop=0;
        };
        const update=add(row,"button","radio-mix-edit");
        glyph(update,"edit",t("Редагувати","Edit")+" · "+mix.name);
        update.onclick=()=>edit(mix);
        const del=add(row,"button","radio-mix-delete");
        glyph(del,"trash",t("Видалити","Delete")+" · "+mix.name);
        del.onclick=()=>{
          if(confirmId!==mix.id){
            confirmId=mix.id;
            info.textContent=t("Натисни кошик ще раз, щоб видалити «","Tap trash again to delete “")+mix.name+t("».","”.");
            for(const btn of list.querySelectorAll(".radio-mix-delete"))btn.classList.toggle("confirm",btn===del);
            return;
          }
          save({action:"delete",id:mix.id});
        };
      }
      if(!mixes.length&&loaded)add(list,"p","radio-note",t("Вибери кілька станцій і гортай лише їх. Можна зібрати до 12 добірок.","Choose stations to swipe between. Create up to 12 mixes."));
      const suggest=add(list,"button","radio-lib-new",t("Запропонувати станцію","Suggest a station"));
      suggest.onclick=suggestStation;
      for(const item of suggestions){
        const row=add(list,"div","radio-mix");
        const desc=add(row,"span","radio-copy");
        add(desc,"strong","",item.name);
        add(desc,"small","",t("На перевірці","In review")+" · "+item.url);
        const withdraw=add(row,"button","radio-withdraw",t("Відкликати","Withdraw"));
        withdraw.onclick=()=>save({action:"withdraw",id:item.id});
      }
    }else{
      const stations=tab==="favorites"?favorites:ordered.filter(id=>!hidden.has(id));
      if(!stations.length&&!bookmarks.length&&loaded)add(list,"p","radio-note",t("Торкнися серця біля станції, щоб додати її сюди.","Tap the heart on a station to save it here."));
      for(const id of stations){
        const row=add(list,"div","radio-station-row");
        const pick=buttonRow(row,"radio-pick",id);
        star(row,id,label(id));
        if(tab==="all"){
          const remove=add(row,"button","radio-hide-station");
          glyph(remove,"close",t("Приховати на цьому пристрої","Hide on this device")+" · "+label(id));
          remove.disabled=stations.length===1;
          remove.onclick=()=>setHidden(id,true);
        }
        if(air.stations[id].country==="UA")add(pick,"span","radio-country-tag","UA");
        add(pick,"span","radio-play-symbol").innerHTML=icon("play");
        pick.onclick=()=>{
          queue=tab==="favorites"?"favorites":"";
          choose(id);
          root.scrollTop=0;
        };
      }
      if(tab==="all"&&hidden.size){
        const panel=add(list,"details","radio-hidden");
        add(panel,"summary","",t("Приховані","Hidden")+" · "+hidden.size);
        for(const id of hidden){
          const restore=add(panel,"button","radio-restore-station",label(id));
          restore.dataset.station=id;
          add(restore,"span","",t("Повернути","Restore"));
          restore.onclick=()=>setHidden(id,false);
        }
      }
      if(tab==="favorites"&&bookmarks.length){
        add(list,"p","radio-note",t("Закладки","Bookmarks"));
        for(const s of bookmarks){
          const row=add(list,"div","radio-station-row");
          const target=add(row,"div","radio-row");
          const text=add(target,"span","radio-copy");
          add(text,"strong","",s.name).dir="auto";
          add(text,"small","",t("Ефір поки недоступний","Stream not yet available"));
          star(row,s.id,s.name,true);
        }
      }
    }
    paint();
  }
  function consume(data){
    bookmarks=data.bookmarks||[];
    favorites=playable(data.favorites);
    mixes=data.mixes.map(m=>({...m,stations:playable(m.stations)}));
    suggestions=data.suggestions;
    liked.disabled=!favorites.length;
    if(queue&&queue!=="favorites"&&!sequence().length)queue="";
    loaded=true;
    confirmId="";
    info.textContent="";
    render();
    refresh();
  }
  async function load(){
    if(saving)return;
    const ticket=++request;
    try{
      const response=await fetch(endpoint,{headers:{Accept:"application/json"},cache:"no-store",redirect:"error"});
      if(!response.ok)throw Error();
      const data=await response.json();
      if(ticket===request)consume(data);
    }catch{
      if(ticket!==request)return;
      info.textContent=t("Не вдалося оновити добірки. ","Couldn't load your mixes. ");
      add(info,"button","radio-lib-new",t("Повторити","Retry")).onclick=load;
    }
  }
  async function save(payload,from=null,listen=false){
    if(saving)return;
    ++request;
    saving=true;
    const status=["favorite","bookmark","directory"].includes(payload.action)&&home.hidden?root.querySelector(".radio-feedback"):
      from?.querySelector(".radio-lib-status")||info;
    status.textContent=t("Зберігаємо…","Saving…");
    const submit=from?.querySelector('[type="submit"]');
    if(submit)submit.disabled=true;
    paint();
    try{
      const response=await fetch(endpoint,{
        method:"POST",redirect:"error",
        headers:{Accept:"application/json","Content-Type":"application/json",
                 "X-CSRF-Token":document.querySelector('meta[name="csrf-token"]').content},
        body:JSON.stringify(payload)
      });
      if(!response.ok)throw Error(String(response.status));
      const data=await response.json();
      if(payload.action==="directory" && typeof data.added==="string"){
        onDirectory(data.added,listen);
        return;
      }
      if(payload.action==="favorite" && !payload.value && payload.station.startsWith("personal_")){
        onDirectory("",false);
        return;
      }
      consume(data);
      if(["bookmark","favorite"].includes(payload.action)){
        status.textContent=payload.value?t("Додано до улюблених","Added to favorites"):t("Вилучено з улюблених","Removed from favorites");
      }
      if(from&&root.open&&!from.hidden){
        homeView();
        changeTab("mixes");
      }
    }catch(e){
      if(e.message==="400"&&payload.action==="suggest"){
        status.textContent=t("Перевір адресу. Можна надіслати до 8 різних потоків без параметрів у посиланні.","Check the URL. Submit up to 8 distinct streams without query parameters.");
      }else status.textContent=t("Не вдалося зберегти. Перевір дані й повтори.","Could not save. Check the details and retry.");
      if(e.message==="404"){confirmId="";loaded=false;}
    }finally{
      saving=false;
      if(submit)submit.disabled=false;
      paint();
    }
  }
  favorite.onclick=()=>save({action:"favorite",station:selected(),value:!favorites.includes(selected())});
  function section(active,name){
    home.hidden=true;
    plus.hidden=true;
    back.hidden=false;
    editor.hidden=active!==editor;
    form.hidden=active!==form;
    root.scrollTop=0;
    active.querySelector(".radio-lib-status").textContent="";
    title.textContent=name;
    back.focus({preventScroll:true});
  }
  function entry(parent,cls,prompt,limit=36){
    const input=add(parent,"input",cls);
    input.placeholder=prompt;
    input.setAttribute("aria-label",prompt);
    input.required=true;
    input.maxLength=limit;
    input.autocomplete="off";
    return input;
  }
  const suggestBtn=add(editor,"button","radio-suggest-open",t("Запропонувати станцію за посиланням","Suggest a station by URL"));
  suggestBtn.insertAdjacentHTML("afterbegin",icon("link"));
  suggestBtn.onclick=suggestStation;
  const name=entry(editor,"radio-mix-name",t("Назва добірки","Mix name"));
  const presets=add(editor,"div","radio-presets");
  const ua=add(presets,"button","",t("Україна","Ukraine"));
  ua.onclick=()=>{draft=[...ukrainian];if(!name.value.trim())name.value=ua.textContent;mark();};
  const liked=add(presets,"button","",t("Улюблені","Favorites"));
  liked.onclick=()=>{draft=[...favorites];mark();};
  const reset=add(presets,"button","",t("Очистити","Clear"));
  reset.onclick=()=>{draft=[];mark();};
  const count=add(editor,"p","radio-note");
  const grid=add(editor,"div","radio-choice-list");
  for(const id of ordered){
    const item=choices[id]=buttonRow(grid,"radio-choice",id);
    add(item,"span","radio-choice-index");
    item.onclick=()=>{
      if(draft.includes(id))draft=draft.filter(s=>s!==id);
      else draft.push(id);
      mark();
    };
  }
  function mark(){
    count.textContent=t("Порядок відтворення","Playback order")+" · "+draft.length;
    for(const [id,button] of Object.entries(choices)){
      const n=draft.indexOf(id);
      button.setAttribute("aria-pressed",String(n!==-1));
      button.lastElementChild.textContent=n===-1?"+":String(n+1);
    }
    send.disabled=!draft.length;
  }
  const footer=add(editor,"div","radio-lib-footer");
  add(footer,"div","radio-lib-status").setAttribute("role","status");
  const send=add(footer,"button","radio-save",t("Зберегти добірку","Save mix"));
  send.type="submit";
  editor.onsubmit=e=>{
    e.preventDefault();
    if(!draft.length||!name.value.trim())return name.focus();
    save({action:"save",...(editing?{id:editing}:{}),name:name.value.trim(),stations:draft},editor);
  };
  function edit(mix){
    section(editor,mix?t("Змінити добірку","Edit mix"):t("Нова добірка","New mix"));
    name.value=mix?.name||"";
    editing=mix?.id||"";
    draft=mix?[...mix.stations]:[selected()];
    liked.disabled=!favorites.length;
    suggestBtn.hidden=!!mix;
    mark();
  }
  plus.onclick=()=>edit();
  const proposed=entry(form,"radio-proposal-name",t("Назва станції","Station name"));
  const url=entry(form,"radio-proposal-url","https://radio.example.org/live.mp3",192);
  url.type="url";
  url.setAttribute("aria-label",t("Посилання на прямий ефір","Live stream URL"));
  add(form,"p","radio-note",t("Додай публічне HTTPS-посилання на аудіопотік без ключів та параметрів. Модератор перевірить пропозицію перед додаванням до каталогу.","Enter a public HTTPS audio stream without keys or parameters. A moderator reviews suggestions before inclusion."));
  add(form,"div","radio-lib-status").setAttribute("role","status");
  add(form,"button","radio-submit-url",t("Надіслати на перевірку","Send for review")).type="submit";
  function suggestStation(){
    form.reset();
    section(form,t("Нова станція","New station"));
  }
  form.onsubmit=e=>{
    e.preventDefault();
    if(!proposed.value.trim())return proposed.focus();
    save({action:"suggest",name:proposed.value.trim(),url:url.value.trim()},form);
  };
  function hide(search){
    editor.hidden=form.hidden=true;
    plus.hidden=search;
    confirmId="";
    if(!search){info.textContent="";render();}
  }
  root.addEventListener("close",()=>{form.reset();name.value="";confirmId="";});
  function resumeQueue(key){
    if(typeof key!=="string"||!key||key.length>64)return;
    queue=key;
    tab=key==="favorites"?"favorites":"mixes";
    load();
  }
  return {paint,directoryRow,hide,load,sequence,step,resumeQueue,currentQueue:()=>queue,resetQueue:()=>{queue="";tab="all";}};
};
