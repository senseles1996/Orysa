// One player per tab. Only an explicit tap can turn private playback into
// a shared live session in the open conversation.
// Directory additions are private and reload into an exact server CSP.
(() => {
  "use strict";
  const account = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const nav = document.querySelector("header.topbar .nav");
  const chat = document.querySelector("body:is(.direct-chat,.group-chat) .conversation-head");
  if (!account || !nav || !window.HTMLDialogElement?.prototype.showModal) return;
  const key = "orysa:radio:v1", addedKey="orysa:radio:directory";
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const label = t("Радіо","Radio");
  const air=window.OrysaStations;
  const {stations:channels,isLive}=air;
  let selected=air.keys[0],titleText="";
  const tracks = {
    ...Object.fromEntries(air.keys.map(k=>[k,[channels[k].name,channels[k].genre]])),
    dusk:["Dusk",t("Вечірній джаз · lo-fi","Evening jazz · lo-fi")],
    bloom:["Bloom",t("Синтпоп · ритм","Synth pop · beats")],
    tide:["Tide",t("Океан · ембієнт","Ocean · ambient")]
  };
  const icons = {
    plus:'<path d="M5 12h14M12 5v14"/>',
    heart:'<path d="M12 20.5 3.6 12a5.9 5.9 0 0 1 8.4-8 5.9 5.9 0 0 1 8.4 8Z" transform="translate(0 1)"/>',
    trash:'<path d="M4 6h16M9 6V3h6v3M6 7l1 14h10l1-14M10 10v7m4-7v7"/>',
    edit:'<path d="m4 16 12-12a2.8 2.8 0 0 1 4 4L8 20l-5 1ZM14 6l4 4"/>',
    speed:'<path d="M14 2 4 14h7l-1 8 10-12h-7Z"/>',
    duo:'<circle cx="9" cy="7" r="3.5"/><path d="M2 20v-1a6 5 0 0 1 14 0v1M16 4a3.5 3.5 0 0 1 0 7m2 3q4 1 4 6"/>',
    wave:'<path d="M3 10v4m4-9v14m5-17v20m5-16v12m4-9v6"/>',
    play:'<path d="M7 4.5v15L20 12Z" fill="currentColor"/>',
    pause:'<path stroke-width="4" d="M8 5v14m8-14v14"/>',
    close:'<path d="M6 6l12 12M18 6 6 18"/>',
    link:'<path d="M6 18 18 6M6 6h12v12"/>',
    next:'<path d="m9 5 7 7-7 7"/>',
    back:'<path d="m15 5-7 7 7 7"/>'
  };
  const icon = name => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>';
  function add(parent,tag,cls,text) {
    const el=document.createElement(tag);
    el.className=cls;
    if(tag==="button")el.type="button";
    if(text)el.textContent=text;
    parent.append(el);
    return el;
  }
  function glyph(button,name,title){
    button.innerHTML=icon(name);
    button.title=title;
    button.setAttribute("aria-label",title);
  }
  function link(parent,cls,url,caption) {
    const a=add(parent,"a",cls,caption);
    a.target="_blank";
    a.rel="noopener noreferrer";
    a.href=url;
    a.insertAdjacentHTML("beforeend",icon("link"));
    return a;
  }
  const root=add(document.body,"dialog","radio-sheet");
  root.setAttribute("aria-labelledby","radio-title");
  const titleBar=add(root,"div","radio-titlebar");
  const back=add(titleBar,"button","radio-icon");
  glyph(back,"back",t("Назад","Back"));
  const title=add(titleBar,"h2","",label);
  title.id="radio-title";
  const close=add(titleBar,"button","radio-icon");
  glyph(close,"close",t("Закрити","Close"));
  close.onclick=()=>root.close();
    // Retain the initial hit target while WebKit dismisses the keyboard.
    close.addEventListener("pointerdown",event=>{
      if(!event.isPrimary||event.button!==0)return;
      event.preventDefault();
      try{close.setPointerCapture(event.pointerId);}catch{}
    });

  root.onclick=e=>{
    if(e.target!==root)return;
    const r=root.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)root.close();
  };
  const home=add(root,"div","radio-home");
  const card=add(home,"div","radio-feature");
  const dial=add(card,"div","radio-dial");
  add(dial,"span","radio-live",t("Прямий ефір","Live stream"));
  const number=add(dial,"span","radio-index");
  const text=add(card,"div","radio-copy");
  const source=link(text,"radio-source",channels[selected].site,"");
  source.setAttribute("aria-live","polite");
  const genre=add(text,"span","radio-genre");
  const song=add(text,"span","radio-track");
  const controls=add(card,"div","radio-deck");
  const credit=add(home,"p","radio-credit");
  const prev=add(controls,"button","radio-prev");
  glyph(prev,"back",t("Попередня станція","Previous station"));
  const capsule=add(controls,"div","radio-capsule");
  const wave=()=> {
    const bars=add(capsule,"span","radio-bars");
    bars.setAttribute("aria-hidden","true");
    for(let i=0;i<5;i++)add(bars,"i","");
  };
  wave();
  const power=add(capsule,"button","radio-toggle");
  wave();
  const next=add(controls,"button","radio-next");
  glyph(next,"next",t("Наступна станція","Next station"));

  function step(dir){
    if(shared){
      document.dispatchEvent(new CustomEvent("orysa:tune-radio",{detail:dir}));
      return;
    }
    const target=library.step(selected,dir);
    if(target===selected)return;
    selected=target;
    // A deliberate swipe can skip an unavailable stream in one gesture.
    // Paused listeners and silent previews still require an explicit play.
    if(isLive(id)&&(active()||state==="error"))play(selected);
    else{
      if(isLive(id)){id=selected;state="paused";}
      paint();
    }
  }
  next.onclick=()=>step(1);
  prev.onclick=()=>step(-1);
  power.onclick=()=>play(selected);
  air.swipe(card,step);
  card.onkeydown=e=>{
    if(e.key==="ArrowLeft"||e.key==="ArrowRight"){
      e.preventDefault();step(e.key==="ArrowRight"?1:-1);
    }
  };
  const together=chat?.querySelector(".together-bar");
  const invite=add(home,"button","radio-invite");
  invite.insertAdjacentHTML("afterbegin",icon("wave"));
  const inviteLabel=add(invite,"span","");
  invite.hidden=!together;
  invite.onclick=()=>{
    root.close();
    document.dispatchEvent(new CustomEvent("orysa:invite-radio",{detail:selected}));
  };
  if(together) add(home,"p","radio-note radio-invite-note",t(
    "Пауза зупиняє звук лише в тебе.",
    "Both can see who's listening. Pause affects only you."));
  if(together){
    const sendLink=add(home,"button","radio-send-link",t("Музика удвох та посилання","Music together and links"));
    sendLink.onclick=()=>{root.close();document.dispatchEvent(new Event("orysa:radio-links"));};
  }
  const message=add(home,"div","radio-message");
  message.setAttribute("role","status");
  credit.before(message);
  const dismiss=add(home,"button","radio-dismiss",t("Вимкнути й закрити плеєр","Stop and close player"));
  dismiss.onclick=()=>{clear();root.close();};
  const browse=add(home,"button","radio-row radio-browse");
  browse.innerHTML=icon("wave");
  const hint=add(browse,"span","radio-copy");
  add(hint,"strong","",t("Знайти станцію","Find a station"));
  add(hint,"small","",t("Каталог Radio Browser · збереження в Orysa","Radio Browser directory · save in Orysa"));
  browse.insertAdjacentHTML("beforeend",icon("next"));
  add(home,"p","radio-note",t("Гортай станції свайпом або стрілками. Під час прослуховування пристрій з’єднується зі станцією.",
    "Swipe or use the arrows to tune. Listening connects your device to the station."));
  const library=window.OrysaRadioLibrary({air,account,add,glyph,icon,t,root,home,back,close,title,dial,
    anchor:browse,selected:()=>selected,refresh:paintStation,homeView:()=>view(false),
    onHide:(station,fallback)=>{
      if(shared||station!==selected)return;
      selected=fallback;
      if(id===station)clear();
    },
    onDirectory:(station,listen)=>{
      // New source requires the authenticated page's updated exact media-src.
      // Keep only the station ID and account in session storage.
      try{sessionStorage.setItem(addedKey,JSON.stringify({account,station,listen,at:Date.now()}));}catch{}
      location.reload();
    },
    choose:station=>{
      if(station===id&&active())paintStation();
      else play(station);
    }});
  selected=library.sequence()[0]||selected;
  // Explicitly opt in before contacting another station. A connection hint
  // never starts a second stream and is optional for the user agent.
  const speed=add(home,"label","radio-speed");
  speed.insertAdjacentHTML("beforeend",icon("speed"));
  const detail=add(speed,"span","radio-copy");
  add(detail,"strong","",t("Швидке гортання","Quick tuning"));
  add(detail,"small","",t("Завчасне з’єднання з наступною станцією","Connect to the next station in advance"));
  const quick=add(speed,"input","radio-quick");
  quick.type="checkbox";
  const speedKey="orysa:radio:quick:"+account;
  try{quick.checked=localStorage.getItem(speedKey)==="1";}catch{}
  home.querySelector(".radio-library").before(speed);
  const eq=add(home,"div","radio-eq");
  speed.before(eq);
  eq.setAttribute("role","group");
  eq.setAttribute("aria-label",t("Вигляд еквалайзера","Equalizer style"));
  for(const [value,name,path] of [
    ["dots",t("Крапки","Dots"),"M2 10h.1M7 8h.1M12 9h.1M17 11h.1M22 9h.1"],
    ["thread",t("Нитка","Thread"),"M1 10Q7 5 12 10T23 10"],
    ["silk",t("Шовк","Silk"),"M1 9Q5 2 12 9T23 9M1 10Q7 17 12 10T23 10"],
    ["classic",t("Класика","Classic"),"M1 9Q6 1 12 9T23 9M1 12Q6 4 12 12T23 12"],
    ["aurora",t("Сяйво","Aurora"),"M2 4v6l5 4V6m5 2v8l5-4V5m5-2v5"],
    ["wings",t("Крила","Wings"),"M12 14Q9 5 1 4Q4 11 12 14Q15 5 23 4Q20 11 12 14M5 12L10 15M19 12L14 15"],
    ["infinity",t("Orysa ∞","Infinity"),"M12 10C-2 -7 -2 27 12 10S26 27 12 10Z"],
    ["spectrum",t("Спектр","Spectrum"),"M1 10h3l2-4 2 8 3-12 3 15 2-10 2 6 2-3h3"]
  ]){
    const item=add(eq,"button","",name);
    item.dataset.eq=value;
    if(value==="infinity")item.title=t("Нескінченність","Infinity");
    item.insertAdjacentHTML("afterbegin",'<svg aria-hidden="true" viewBox="0 0 24 20"><path d="'+path+'"/></svg>');
    item.setAttribute("aria-pressed",String(value===air.equalizer()));
    item.onclick=()=>selectStyle(item,true);
  }
  // Only the style rail scrolls. Keep the sheet and the tuned station in place.
  const options=Array.from(eq.children);
  const reduced=matchMedia("(prefers-reduced-motion: reduce)");
  let settleTimer;
  function centerStyle(item,animate=false){
    if(!eq.clientWidth)return;
    const a=item.getBoundingClientRect(),b=eq.getBoundingClientRect();
    eq.scrollBy({left:a.left+a.width/2-b.left-b.width/2,
      behavior:animate&&!reduced.matches?"smooth":"instant"});
  }
  function selectStyle(item,center=false){
    clearTimeout(settleTimer);
    air.equalizer(item.dataset.eq);
    for(const opt of options){
      opt.setAttribute("aria-pressed",String(opt===item));
      opt.tabIndex=opt===item?0:-1;
    }
    if(center)centerStyle(item,true);
  }
  function restoreStyle(){
    const item=options.find(opt=>opt.dataset.eq===air.equalizer());
    if(item){selectStyle(item);centerStyle(item);}
  }
  function settleStyle(){
    clearTimeout(settleTimer);
    if(!eq.clientWidth||!root.open)return;
    const r=eq.getBoundingClientRect(),middle=r.left+r.width/2;
    let nearest=null,best=Infinity;
    for(const opt of options){
      const rect=opt.getBoundingClientRect();
      const delta=Math.abs(rect.left+rect.width/2-middle);
      if(delta<best){best=delta;nearest=opt;}
    }
    if(best<2)selectStyle(nearest);
  }
  eq.addEventListener("scroll",()=>{
    clearTimeout(settleTimer);
    settleTimer=setTimeout(settleStyle,140);
  },{passive:true});
  eq.addEventListener("scrollend",settleStyle);
  eq.addEventListener("keydown",event=>{
    const i=options.indexOf(event.target);
    if(i<0)return;
    const step=getComputedStyle(eq).direction==="rtl"?-1:1;
    const next={ArrowLeft:i-step,ArrowRight:i+step,Home:0,End:options.length-1}[event.key];
    if(!Number.isInteger(next))return;
    event.preventDefault();
    const item=options[Math.max(0,Math.min(options.length-1,next))];
    item.focus({preventScroll:true});
    selectStyle(item,true);
  });
  if(window.ResizeObserver)new ResizeObserver(restoreStyle).observe(eq);
  root.addEventListener("close",()=>clearTimeout(settleTimer));
  let hintLink=null;
  function prepare(){
    const can=quick.checked&&isLive(id)&&active()&&!buffering&&!document.hidden&&
      !navigator.connection?.saveData&&(shared||root.open&&!home.hidden);
    const next=can&&(shared?air.step(id,1):library.step(id,1));
    const url=next&&next!==id&&!channels[next].community?new URL(channels[next].stream).origin+"/":"";
    if(hintLink?.href===url)return;
    hintLink?.remove();hintLink=null;
    if(!url)return;
    hintLink=document.createElement("link");
    hintLink.rel="preconnect";
    hintLink.href=url;
    document.head.append(hintLink);
  }
  quick.onchange=()=>{
    try{localStorage.setItem(speedKey,quick.checked?"1":"0");}catch{}
    prepare();
  };

  const directory=add(root,"div","radio-directory");
  const fields=add(directory,"div","radio-fields");
  const region=add(fields,"select","radio-country");
  region.setAttribute("aria-label",t("Країна","Country"));
  for(const [code,name] of [["UA",t("Україна","Ukraine")],["US",t("США","USA")],["ES",t("Іспанія","Spain")],
                             ["PL",t("Польща","Poland")],["world",t("Увесь світ","World")]]){
    add(region,"option","",name).value=code;
  }
  const query=add(fields,"input","radio-search");
  query.type="search";
  query.autocomplete="off";
  query.placeholder=t("Назва чи жанр","Name or genre");
  query.setAttribute("aria-label",query.placeholder);
  const notice=add(directory,"p","radio-note");
  notice.setAttribute("role","status");
  const retry=add(directory,"button","radio-retry",t("Повторити","Retry"));
  const list=add(directory,"div","radio-results");
  const feedback=add(directory,"p","radio-lib-status radio-feedback");
  feedback.setAttribute("role","status");
  list.before(feedback);
  let stations=[], stale=false, request=null;
  function filter(){
    const term=query.value.toLocaleLowerCase().trim();
    list.replaceChildren();
    const seen=new Set();
    // Search the player catalog immediately, even while the public directory
    // is offline. External results can only refer to a known player ID.
    if(term || !retry.hidden){
      for(const station of air.keys){
        const channel=channels[station];
        if(region.value!=="world" && channel.country!==region.value)continue;
        if(![channel.name,channel.genre].join(" ").toLocaleLowerCase().includes(term))continue;
        seen.add(station);
        library.directoryRow(list,channel,station);
      }
    }
    if(!stations.length)return;
    for(const s of stations){
      const privateId="personal_"+String(s.id).replaceAll("-","");
      const station=air.isLive(privateId)?privateId:typeof s.station==="string"&&air.isLive(s.station)?s.station:null;
      if(!/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(s.id) ||
         ![s.name,s.tags,channels[station]?.name].join(" ").toLocaleLowerCase().includes(term))continue;
      const key=station||s.id;
      if(seen.has(key))continue;
      seen.add(key);
      library.directoryRow(list,s,station);
    }
    notice.textContent=!list.children.length ? t("Спробуй іншу назву або жанр.","Try another name or genre.") :
      (stale?t("Збережений список. ","Saved list. "):"")+t("Серце зберігає станцію без запуску ефіру.","Tap the heart to save without starting playback.");
  }
  async function load(){
    request?.abort();
    const pending=request=new AbortController();
    const timer=setTimeout(()=>pending.abort(),16000);
    stations=[];
    retry.hidden=true;
    filter();
    notice.textContent=t("Шукаємо станції…","Finding stations…");
    try{
      const response=await fetch("/api/radio?region="+encodeURIComponent(region.value),
        {signal:pending.signal,headers:{Accept:"application/json"},redirect:"error"});
      if(!response.ok)throw new Error();
      const data=await response.json();
      if(request!==pending)return;
      if(!Array.isArray(data.stations)||!data.stations.length)throw new Error();
      stations=data.stations;
      stale=data.stale;
      filter();
    }catch{
      if(request!==pending)return;
      notice.textContent=t("Зовнішній каталог недоступний. Пошук працює серед станцій Orysa.",
        "Directory unavailable. You can still search Orysa stations.");
      retry.hidden=false;
      filter();
    }finally{clearTimeout(timer);}
  }
  function cancel(){
    request?.abort();
    request=null;
  }
  function view(search){
    library.hide(search);
    title.textContent=search?t("Станції","Stations"):label;
    directory.hidden=back.hidden=!search;
    home.hidden=search;
    root.scrollTop=0;
    feedback.textContent="";
    if(search){back.focus();load();}
    else {cancel();if(root.open)power.focus({preventScroll:true});}
    prepare();
  }
  query.oninput=filter;
  region.onchange=retry.onclick=load;
  browse.onclick=()=>view(true);
  back.onclick=()=>view(false);
  root.addEventListener("close",()=>{cancel();prepare();});

  const profile=document.querySelector("body.world-profile .topbar .loft-top:has([data-account])");
  const strip=add(chat||profile||nav,"section","radio-mini");
  air.swipe(strip,dir=>{if(isLive(id))step(dir);});
  strip.setAttribute("aria-label",label);
  if(!chat)(profile||nav).prepend(strip);
  const launcher=add(strip,"button","radio-launch");
  launcher.setAttribute("aria-haspopup","dialog");
  const share=add(strip,"button","radio-share",t("Разом","Together"));
  share.setAttribute("aria-haspopup","dialog");
  share.onclick=()=>{open();invite.focus();};
  const toggle=add(strip,"button","radio-mini-toggle");
  const remove=add(strip,"button","radio-remove");
  glyph(remove,"close",t("Вимкнути радіо","Turn off radio"));
  function open(){
    if(locked||root.open)return;
    if(shared){
      document.dispatchEvent(new Event("orysa:radio-controls"));
      return;
    }
    inviteLabel.textContent=together&&!together.hidden?t("До поточного сеансу","Current session"):
      t("Запросити слухати разом","Invite to listen live");
    view(false);
    root.showModal();
    restoreStyle();
    // Detect a reserved system strip only in portrait home-screen mode.
    if(navigator.standalone){
      let hint=home.querySelector(".radio-inset-note");
      if(!hint)hint=add(home,"p","radio-note radio-inset-note","");
      hint.style.paddingTop="env(safe-area-inset-top, 0px)";
      const inset=parseFloat(getComputedStyle(hint).paddingTop);
      hint.style.removeProperty("padding-top");
      const gap=screen.height-window.innerHeight;
      hint.hidden=!(innerHeight>innerWidth && inset===0 && gap>=20 && gap<=100);
      hint.textContent=hint.hidden?"":t(
        "iOS залишила "+gap+" px над плеєром. Спробуй додати Orysa з Safari на початковий екран ще раз.",
        "iOS reserved "+gap+" px above the player. Try adding Orysa to the Home Screen again from Safari.");
    }
    library.load();
    prepare();
  }
  launcher.onclick=open;
  if(chat){
    const button=add(chat,"button","chat-icon chat-radio");
    glyph(button,"wave",label);
    button.setAttribute("aria-haspopup","dialog");
    button.onclick=open;
    const anchor=chat.querySelector(":scope > :is(.call-pair,.chat-call,.chat-more)");
    (anchor||strip).before(button);
  }
  const tools=document.querySelector(chat && document.body.matches(".group-chat")?"dialog.group-options":"dialog.chat-tools");
  if(chat && tools){
    const entry=add(tools,"button","dm-item radio-shortcut",together?label:t("Радіо для себе","Personal radio"));
    if(together)add(entry,"small","",t("Для себе або вдвох","Solo or together"));
    entry.insertAdjacentHTML("afterbegin",icon("wave"));
    const after=tools.querySelector(".together-open")||tools.querySelector(".sheet-head");
    const actions=tools.querySelector(".pair-actions");
    if(actions){
      entry.querySelector("small")?.remove();
      entry.setAttribute("aria-haspopup","dialog");
      actions.append(entry);
    }else if(after)after.after(entry);
    entry.onclick=()=>{tools.close();open();};
  }
  let locked=false, id="", state="idle", audio=null, engine=null, timer, metadata, generation=0;
  let shared=false, buffering=false, audioEvents=null, slowTimer=0;
  let traveling=false,sharedMini=false,startPromise=null,metadataDue=0;
  let elapsed=0, since=0;
  const active=()=>state==="playing"||state==="loading";
  const position=()=>elapsed+(since?performance.now()-since:0);
  function systemPlayer(){
    const playing=state==="playing"&&!buffering;
    air.visualize(id,playing,titleText,state==="loading"||buffering);
    air.media(playing?id:null,titleText,{
      pause:()=>pause(),play:()=>{if(!active())play(id,false,shared);},
      nexttrack:()=>step(1),previoustrack:()=>step(-1)
    });
  }
  document.addEventListener("visibilitychange",()=>{
    air.visualize(id,state==="playing"&&!buffering,titleText,state==="loading"||buffering);
    prepare();
  });
  function paintStation(){
    const channel=channels[selected];
    const playing=id===selected&&active();
    if(card.dataset.station!==selected){
      card.dataset.station=selected;
      air.tint(root,selected);
      source.removeAttribute("href");
      source.textContent=channel.name;
      if(channel.site){
        source.href=channel.site;
        source.insertAdjacentHTML("beforeend",icon("link"));
      }
      genre.textContent=channel.genre;
      air.credit(credit,selected);
      if(root.open&&!matchMedia("(prefers-reduced-motion: reduce)").matches){
        text.animate?.([{opacity:.35,transform:"translateY(4px)"},{opacity:1,transform:"none"}],{duration:220});
      }
    }
    library.paint();
    const order=shared?air.keys.filter(k=>!channels[k].personal):library.sequence();
    number.textContent=String(order.indexOf(selected)+1).padStart(2,"0")+" / "+String(order.length).padStart(2,"0");
    const single=!order.length||(order.length===1&&order[0]===selected);
    next.disabled=prev.disabled=single;
    song.textContent=playing?(state==="loading"||buffering?t("Підключення…","Connecting…"):
      titleText||t("Прямий ефір","Live stream")):t("Натисни, щоб слухати","Tap to listen");
    prepare();
    card.classList.toggle("is-playing",playing&&state==="playing"&&!buffering);
    glyph(power,playing?"pause":"play",(playing?t("Зупинити ","Stop "):t("Увімкнути ","Play "))+channel.name);
    power.setAttribute("aria-pressed",String(playing));
  }
  function paint(){
    const current=id && tracks[id][0];
    paintStation();
    air.tint(strip,id);
    systemPlayer();
    strip.hidden=shared&&!sharedMini||!!chat&&!id;
    strip.classList.toggle("radio-with-friend",shared&&sharedMini);
    share.hidden=shared||!together||!isLive(id)||!!channels[id]?.personal;
    if(invite)invite.disabled=!!channels[selected]?.personal;
    dismiss.hidden=!id;
    toggle.hidden=!id;
    remove.hidden=!chat||!id;
    strip.dataset.state=state;
    const caption=state==="loading"?t("Підключення…","Connecting…"):
      state==="error"?t("Спробуй ще раз","Try again"):state==="playing"?t("Грає","Playing"):t("Поновити","Resume");
    const action=active()?t("Зупинити","Stop"):t("Увімкнути","Play");
    const heading=shared?t("Разом · Повернутися до чату","Together · Return to chat"):label;
    glyph(launcher,shared?"duo":"wave",current?[heading,current,caption].join(" · "):label);
    if(current)add(launcher,"span","",(shared?t("Разом · ","Together · "):"")+current+(chat?" · "+caption:""));
    if(current)glyph(toggle,active()?"pause":"play",action+" "+current);
    message.textContent=state==="error"?t("Звук недоступний. Спробуй ще раз або обери іншу станцію.",
      "Audio unavailable. Try again or choose another station."):state==="blocked"?t("Натисни ▶, щоб поновити звук.",
      "Tap play to resume sound."):"";
    if(shared)document.dispatchEvent(new Event("orysa:live-status"));
  }
  function releaseMeter(el){
    const meter=el.orysaMeter;
    if(!meter)return;
    meter.detach?.();
    meter.ctx.close().catch(()=>{});
    delete el.orysaMeter;
  }
  // Prepare during the play gesture. Never route an opaque stream through
  // Web Audio: browsers would replace its samples with silence.
  function prepareMeter(el){
    if(!window.AudioContext || !air.followBass || matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    try{
      const meter=el.orysaMeter??={ctx:new AudioContext()};
      meter.ctx.resume().catch(()=>{});
      el.crossOrigin="anonymous";
    }catch{}
  }
  function attachMeter(el){
    const meter=el.orysaMeter;
    if(!meter || meter.source || meter.ctx.state!=="running")return;
    try{
      const source=meter.ctx.createMediaElementSource(el);
      source.connect(meter.ctx.destination);
      meter.source=source;
      meter.detach=air.followBass(meter.ctx,source);
    }catch{} // Visualization is optional.
  }
  function stop(reuse=false){
    generation++;
    buffering=false;startPromise=null;metadataDue=0;
    elapsed=position();since=0;
    clearTimeout(timer);clearTimeout(metadata);clearTimeout(slowTimer);
    titleText="";
    audioEvents?.abort();audioEvents=null;
    if(audio){
      audio.pause();
      if(!reuse){
        releaseMeter(audio);
        audio.removeAttribute("src");audio.load();audio.remove();audio=null;
      }
    }
    engine?.destroy();engine=null;
  }
  function pause(next="paused"){
    if(!active())return;
    stop();state=next;paint();
  }
  function clear(){
    stop();id="";state="idle";elapsed=0;paint();
    try{sessionStorage.removeItem(key);}catch{}
  }
  function scheduleMetadata(ticket,delay){
    metadataDue=performance.now()+delay;
    metadata=setTimeout(()=>nowPlaying(ticket),delay);
  }
  async function nowPlaying(ticket){
    if(ticket!==generation)return;
    let delay=15000;
    try{
      if(document.hidden)return;
      const r=await fetch("/api/radio?now="+encodeURIComponent(id),{headers:{Accept:"application/json"},signal:AbortSignal.timeout(8000)});
      if(!r.ok)return;
      const data=await r.json();
      if(ticket===generation && data.title){
        titleText=data.title;
        paintStation();
        systemPlayer();
        delay=35000;
        if(shared)document.dispatchEvent(new Event("orysa:live-status"));
      }
    }catch{} // Losing metadata should never interrupt music.
    finally{
      if(ticket===generation)scheduleMetadata(ticket,delay);
    }
  }
  function watchAudio(ticket,fail){
    audioEvents=new AbortController();
    const options={signal:audioEvents.signal};
    audio.addEventListener("error",()=>{if(audio?.error)fail();},options);
    audio.addEventListener("ended",()=>{if(audio?.ended)fail();},options);
    audio.addEventListener("pause",()=>{if(ticket===generation&&audio?.paused&&state==="playing")pause();},options);
    for(const type of ["waiting","playing"]){
      audio.addEventListener(type,()=>{
        if(ticket!==generation)return;
        buffering=type==="waiting";
        if(state==="playing")paint();
      },options);
    }
  }
  async function play(track,restoring=false,forChat=false){
    if(traveling||locked||document.hidden||!Object.hasOwn(tracks,track))return;
    if(document.querySelector(".incoming-call,.note-studio[open],.call-panel[open]"))return;
    if(id===track && active())return pause();
    stop(isLive(track));
    if(isLive(track))selected=track;
    if(track!==id)elapsed=0;
    id=track;
    const ticket=generation;
    state="loading";

    paint();
    if(!forChat)document.dispatchEvent(new Event("orysa:radio-play"));
    for(const media of document.querySelectorAll("audio,video")){
      if(!media.paused&&!media.muted&&!media.srcObject)media.pause();
    }
    document.querySelector('.music-apple .music-open[aria-expanded="true"]')?.click();
    const fail=()=>{if(ticket===generation)pause("error");};
    timer=setTimeout(restoring && !isLive(track)?()=>pause("blocked"):fail,
                     restoring && !isLive(track)?2500:22000);
    try{
      if(isLive(track)){
        slowTimer=setTimeout(()=>{
          if(ticket===generation&&state==="loading"){
            song.textContent=t("Чекаємо на ефір. Можна гортати далі.","Waiting for the station. Swipe to skip.");
          }
        },3500);
        audio??=add(document.body,"audio","radio-audio");
        audio.preload="none";
        if(forChat || document.body.classList.contains("direct-chat"))prepareMeter(audio);
        audio.src=channels[track].stream;
        // A network/CORS failure can precede rejection of play(). Defer
        // error handling until the unanalysed retry has been attempted.
        let probing=!!audio.crossOrigin;
        watchAudio(ticket,()=>{if(!probing)fail();});
        startPromise=audio.play().catch(error=>{
          if(!probing || ticket!==generation || !audio || traveling ||
             error.name==="NotAllowedError" || error.name==="AbortError")throw error;
          probing=false;
          audioEvents.abort();
          releaseMeter(audio);
          audio.removeAttribute("src");audio.load();audio.remove();
          audio=add(document.body,"audio","radio-audio");
          audio.preload="none";
          audio.src=channels[track].stream;
          watchAudio(ticket,fail);
          return audio.play();
        });
        await startPromise;
        probing=false;
        if(ticket!==generation)return;
        attachMeter(audio);
        if(!channels[track].community)nowPlaying(ticket);
      }else{
        engine=window.OrysaMusic.create(track);
        startPromise=engine.unlock();
        await startPromise;
        if(ticket!==generation)return;
        engine.play(elapsed);
        since=performance.now();
      }
      clearTimeout(timer);clearTimeout(slowTimer);
      state="playing";
      paint();
    }catch(error){
      if(ticket===generation)pause(error.name==="NotAllowedError"||restoring?"blocked":"error");
    }
  }
  toggle.onclick=()=>play(id,false,shared);
  remove.onclick=()=>{
    if(shared)document.dispatchEvent(new Event("orysa:radio-dismiss"));
    else clear();
  };
  for(const type of ["play","volumechange"]){
    document.addEventListener(type,({target})=>{
      if(target!==audio&&target instanceof HTMLMediaElement&&!target.paused&&!target.muted&&target.volume>0)pause();
    },true);
  }
  const interrupt=()=>pause();
  document.addEventListener("submit",({target})=>{if(target.matches('form[action="/logout"]'))clear();},true);
  for(const type of ["orysa:ring","orysa:apple-player","recordstart"])document.addEventListener(type,interrupt,true);
  window.addEventListener("orysa:counts",({detail})=>{
    if(detail.viewer && account!=="/profile/"+detail.viewer)clear();
    else if(detail.incoming?.length)interrupt();
  });
  if(chat){
    const panels=new MutationObserver(()=>{
      if(document.querySelector(".note-studio[open],.call-panel[open]"))pause();
    });
    panels.observe(document.body,{subtree:true,attributeFilter:["open"]});
    window.addEventListener("orysa:depart",()=>panels.disconnect());
    const lock=()=>{locked=true;root.close();clear();};
    document.addEventListener("orysa:chat-locked",lock);
    document.querySelector(".conversation")?.addEventListener("chatdenied",lock);
  }
  // Keep the decoder and its original play promise alive even if a link is
  // tapped during buffering. Only UI, timers and event handlers change owners.
  window.addEventListener("orysa:depart",()=>{
    traveling=true;
    generation++;
    audioEvents?.abort();
    hintLink?.remove();
    request?.abort();
    window.OrysaPlayback={account,id,state,selected,titleText,audio,engine,elapsed,since,
      shared,buffering,startPromise,metadataDue,queue:library.currentQueue()};
    // Late results belonging to the old UI must not control the new owner.
    audio=engine=startPromise=null;
    state="idle";
  });
  async function adopt(prior){
    ({id,state,selected,titleText,audio,engine,elapsed,since,shared,buffering,startPromise}=prior);
    if(prior.locked || prior.account!==account || id&&!Object.hasOwn(tracks,id) ||
        shared&&(!window.OrysaTravelRoom || prior.interrupted)){
      shared=false;
      clear();
      return;
    }
    if(prior.queue)library.resumeQueue(prior.queue);
    if(prior.interrupted && active())return pause();
    const ticket=generation;
    const fail=()=>{if(ticket===generation)pause("error");};
    if(audio){watchAudio(ticket,fail);attachMeter(audio);}
    if(audio?.error||audio?.ended)return fail();
    if(state==="playing"&&audio?.paused)return pause();
    paint();
    if(state==="loading"){
      timer=setTimeout(fail,22000);
      try{
        await startPromise;
        if(ticket!==generation)return;
        clearTimeout(timer);
        if(engine){engine.play(elapsed);since=performance.now();}
        state="playing";
        paint();
      }catch(err){
        if(ticket===generation)pause(err.name==="NotAllowedError"?"blocked":"error");
        return;
      }
    }
    if(state==="playing"&&audio&&!channels[id].community)
      scheduleMetadata(ticket,Math.max(500,prior.metadataDue-performance.now()));
  }
  // A full reload or an incompatible screen can only transfer a brief private
  // playback intent. Never store stream URLs, credentials or chat identifiers.
  window.addEventListener("pagehide",()=>{
    if(traveling)return;
    const resume=state==="playing"||state==="loading";
    stop();
    hintLink?.remove();hintLink=null;
    air.visualize(null,false);air.media(null);
    try{
      if(id&&!locked&&!shared)sessionStorage.setItem(key,JSON.stringify({
        account,id,resume,elapsed,at:Date.now(),queue:library.currentQueue()
      }));
      else sessionStorage.removeItem(key);
    }catch{}
  });
  function restore(cached=false){
    let addition;
    try{
      addition=JSON.parse(sessionStorage.getItem(addedKey));
      sessionStorage.removeItem(addedKey);
    }catch{}
    if(addition?.account===account && Date.now()-addition.at<30000 && !locked){
      try{sessionStorage.removeItem(key);}catch{}
      if(isLive(addition.station)){selected=id=addition.station;state="paused";}
      else {selected=air.keys.find(k=>!channels[k].personal);id="";state="idle";}
      library.resumeQueue("favorites");
      paint();open();
      if(addition.listen&&id&&!document.hidden)play(id,true);
      return;
    }
    let prior;
    try{
      prior=JSON.parse(sessionStorage.getItem(key));
      sessionStorage.removeItem(key);
    }catch{}
    state="idle";id="";elapsed=0;
    if(prior?.account===account && Object.hasOwn(tracks,prior.id) && !locked){
      id=prior.id;
      if(isLive(id))selected=id;
      elapsed=Number.isFinite(prior.elapsed)&&prior.elapsed>=0?prior.elapsed:0;
      state="paused";
      const gap=Date.now()-prior.at;
      if(isLive(id)&&gap>=0&&gap<15000&&prior.queue)library.resumeQueue(prior.queue);
      if(prior.resume && gap>=0 && gap<15000 && !document.hidden &&
         (cached||document.referrer.startsWith(location.origin+"/"))){
        if(!isLive(id))elapsed+=gap;
        return play(id,true);
      }
    }
    paint();
  }
  window.addEventListener("pageshow",event=>{if(event.persisted)restore(true);});
  window.OrysaRadio=Object.freeze({
    open,pause:interrupt,
    get portable(){return !locked&&!!id;},
    get shared(){return shared;},
    showSharedMini(on){sharedMini=on;paint();},
    get station(){return selected;},
    get liveState(){
      if(!isLive(id))return "idle";
      if(state==="playing" && (buffering||audio?.paused))return "loading";
      return state;
    },
    get liveTitle(){return isLive(id)&&state==="playing"?titleText||tracks[id][1]:"";},
    playLive(station=selected){
      if(isLive(station)&&!channels[station].personal&&(id!==station||!active()))play(station,false,true);
    },
    tuneLive(station,manual=false){
      if(!shared||!isLive(station))return;
      if((active()||manual&&state==="error")&&id!==station)play(station,false,true);
      else{
        if(!active()){selected=id=station;state="paused";titleText="";}
        paint();
      }
    },
    shareLive(){
      shared=true;sharedMini=false;
      library.resetQueue();
      paint();
    },
    stopSharing(){
      if(!shared)return;
      shared=false;
      clear();
    }
  });
  const prior=window.OrysaPlayback;
  delete window.OrysaPlayback;
  if(prior)adopt(prior);
  else restore();
})();
