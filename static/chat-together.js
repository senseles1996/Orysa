// The private conversation owns the invitation. A join on another device
// never grants this tab consent to load an external video or start sound.
(() => {
  "use strict";
  window.OrysaBoards = Object.create(null);
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const menu = document.querySelector(".message-form .attach-menu");
  const duel = menu?.querySelector(".duel-option");
  if (!box || !duel || !window.HTMLDialogElement) return;
  const tools = document.querySelector("dialog.chat-tools");
  const header = document.querySelector(".conversation-head");
  const path = menu.closest("form").getAttribute("action") + "/together";
  const account = document.querySelector('.bottom-nav a[href^="/profile/"]')?.pathname;
  const peer = header.querySelector(".author-name")?.textContent.trim() || "@" + box.dataset.pollUser;
  const t = (uk,en) => document.documentElement.lang === "uk" ? uk : en;
  const title = t("Разом","Together");
  const closeLabel = t("Закрити","Close");
  const stations = {
    dusk:["Dusk", t("Вечірній джаз · lo-fi","Evening jazz · lo-fi")],
    bloom:["Bloom", t("Синтпоп · ритм","Synth pop · beats")],
    tide:["Tide", t("Океан · ембієнт","Ocean · ambient")]
  };
  const links = new Map([
    ["https://www.hitfm.ua/","Хіт FM"],
    ["https://ukr.radio/2channel_about",t("Промінь","Promin")],
    ["https://radio.garden/","Radio Garden"]
  ]);
  const symbols = {
    game:'<path d="M8 5h8q4 0 5 6l1 6q0 4-4 1l-3-3H9l-3 3q-4 3-4-1l1-6q1-6 5-6Z"/><path d="M6 10.5h4m-2-2v4m7-1h.1m2.3-2.4h.1"/>',
    close:'<path d="m6 6 12 12M6 18 18 6"/>',
    back:'<path d="m14 5-7 7 7 7"/>',
    play:'<path d="M6 4v16l14-8Z" fill="currentColor"/>',
    pause:'<path d="M8 5v14M16 5v14" stroke-width="4"/>',
    radio:'<path d="M3 9v6m4-10v14M12 3v18m5-15v12m4-9v6"/>',
    music:'<path d="M9 18V5l12-3v13M9 10l12-3"/><ellipse cx="6" cy="18" rx="3" ry="2.6"/><ellipse cx="18" cy="15" rx="3" ry="2.6"/>',
    youtube:'<rect x="2" y="5" width="20" height="14" rx="4"/><path d="M10 9v6l5-3Z" fill="currentColor"/>',
    link:'<path d="M10 13a5 5 0 0 0 7 .1l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7-.1l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    resolve:'<path d="M12 3v18M5 6h14M8 21h8M5 6l-4 9h8ZM19 6l-4 9h8Z"/><path d="M1 15q4 6 8 0M15 15q4 6 8 0"/>',
    together:'<circle cx="9" cy="12" r="6.5"/><circle cx="15" cy="12" r="6.5"/>',
    go:'<path d="M6 18 18 6M7 6h11v11"/>',
    next:'<path d="m10 6 6 6-6 6"/>',
    send:'<path d="m3 10 18-7-7 18-3-8-8-3ZM11 13 21 3"/>'
  };
  const icon = key => '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+symbols[key]+'</svg>';
  function el(root,tag,cls,text) {
    const n = document.createElement(tag);
    n.className = cls;
    if (tag==="button") n.type="button";
    if (text) n.textContent=text;
    root.append(n);
    return n;
  }
  function glyph(button,key,caption) {
    if (button.dataset.glyph !== key) {
      button.innerHTML=icon(key);
      button.dataset.glyph=key;
    }
    button.setAttribute("aria-label",caption);
    button.title=caption;
  }
  function external(root,url,label) {
    const a=el(root,"a","pair-external",label);
    a.target="_blank"; a.rel="noopener noreferrer"; a.href=url;
    a.insertAdjacentHTML("beforeend",icon("go"));
    return a;
  }
  const air=window.OrysaStations;
  const live = s => s?.kind==="radio" && air?.isLive(s.station);
  // A moderator can publish a station after this tab received its catalog
  // and media policy. Only a fresh page can play that stream.
  const missing = s => s?.kind==="radio" && !live(s) && !Object.hasOwn(stations,s.station);
  const isVideo = s => s?.kind==="clip" || s?.kind==="link" || s?.kind==="youtube";
  const directTitle = t("За посиланням","By link");
  const name = s => s.kind==="link" ? directTitle : s.kind==="clip" ? t("Відео Orysa","Orysa video") : s.kind==="youtube" ? "YouTube" : live(s) ? air.stations[s.station].name :
    missing(s) ? t("Нова станція","New station") : "Orysa · "+stations[s.station][0];
  const reloadLabel=t("Оновити","Reload");
  const reloadHint=t("Онови сторінку, щоб слухати","Reload the page to listen");
  let room=null, busy=false, locked=false, player=null, listening=false, muted=false;
  let local="", currentGame=null, pendingInvite=null, expiry, sample=0, ignoreBefore=0;
  let panel="", preview=null, timer=0, activated=0;
  let launch=0, videoState="";
  const hub=el(document.body,"dialog","together-hub");
  hub.setAttribute("aria-labelledby","together-title");
  const top=el(hub,"div","pair-top");
  const back=el(top,"button","pair-icon");
  glyph(back,"back",t("Назад","Back"));
  const caption=el(top,"h2","",title);
  caption.id="together-title";
  const close=el(top,"button","pair-icon");
  glyph(close,"close",closeLabel);
  const body=el(hub,"div","pair-body");
  const warning=el(hub,"div","pair-warning");
  warning.setAttribute("role","status");
  function stopPreview(){
    preview?.destroy();
    preview=null;
  }
  // The attach tray and actions sheet disappear when Together opens. A
  // native dialog cannot restore focus to a button hidden in either tray.
  let returnFocus=null;
  function origin(button){
    if(tools?.contains(button))return header.querySelector(".chat-more");
    if(menu.contains(button))return menu.querySelector(".attach-plus");
    return button instanceof HTMLElement && button!==document.body && !hub.contains(button) ? button : null;
  }
  function view(key,heading,trigger) {
    if(!hub.open)returnFocus=origin(trigger||document.activeElement);
    stopPreview();
    menu.open=false;
    if(tools?.open) tools.close();
    warning.textContent="";
    panel=key;
    body.replaceChildren();
    back.hidden=key==="home";
    caption.textContent=heading;
    if(!hub.open) { document.activeElement?.blur(); hub.showModal(); }
    else close.focus({preventScroll:true});
    hub.scrollTop=0;
  }
  close.onclick=()=>hub.close();
    // Retain the initial hit target while WebKit dismisses the keyboard.
    close.addEventListener("pointerdown",event=>{
      if(!event.isPrimary||event.button!==0)return;
      event.preventDefault();
      try{close.setPointerCapture(event.pointerId);}catch{}
    });

  back.onclick=()=>panel==="station"?radioLinks():panel==="radio-links"?music():home();
  hub.onclose=()=>{
    if(hub.open)return;
    stopPreview();panel="";
    const target=returnFocus;
    returnFocus=null;
    // The hub can hand off to another game, radio picker or media dialog.
    // Do not take focus away from that screen or a newly focused control.
    const current=document.activeElement;
    if(!locked && !document.hidden && box.isConnected && target?.isConnected &&
       !target.disabled && target.getClientRects().length &&
       !document.querySelector("dialog[open],.chats-obscured,.incoming-call") &&
       (current===document.body || !current?.getClientRects().length))
      target.focus({preventScroll:true});
  };
  hub.addEventListener("click",e=>{
    if(e.target!==hub)return;
    const r=hub.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)hub.close();
  });
  const openPearl=duel.onclick;
  const musicOption=menu.querySelector(".song-option");
  const mediaLaunchers=[duel,tools?.querySelector(".duel-shortcut")].filter(Boolean);
  mediaLaunchers.forEach(button=>{
    button.classList.add("together-open");
    button.setAttribute("aria-haspopup","dialog");
    button.replaceChildren();
    el(button,"span",button===duel?"attach-ic":"pair-dot").innerHTML=icon("together");
    el(button,"span","attach-label",button===duel?t("Разом · ігри й медіа","Together · games & media"):title);
    if(button!==duel) el(button,"small","",t("Ігри, YouTube, музика","Games, YouTube, music"));
    button.onclick=()=>home(button);
  });
  // Both launchers use the same session and preserve the unsent chat draft.
  function watch(trigger){
    if(room)return options(false,trigger);
    const draft=document.getElementById("reply-box")?.value.trim()||"";
    youtube(possibleVideo(draft)?draft:"",null,trigger);
  }
  const shortcut=tools?.querySelector(".together-open");
  let quickWatch;
  if(shortcut){
    const actions=el(tools,"div","pair-actions");
    actions.setAttribute("role","group");
    actions.setAttribute("aria-label",title);
    shortcut.before(actions);
    actions.append(shortcut);
    shortcut.querySelector("small")?.remove();
    quickWatch=el(actions,"button","pair-watch");
    quickWatch.setAttribute("aria-haspopup","dialog");
    quickWatch.onclick=()=>watch(quickWatch);
    syncShortcut();
  }
  function syncShortcut(){
    if(!quickWatch)return;
    quickWatch.hidden=!!(local&&live(room));
    const key=room?"together":"youtube";
    const label=room?t("Сеанс","Session"):"YouTube";
    if(quickWatch.dataset.source!==key){
      quickWatch.dataset.source=key;
      quickWatch.innerHTML=icon(key);
      el(quickWatch,"span","",label);
    }
    quickWatch.setAttribute("aria-label",room?label+" · "+name(room):label);
  }
  // Games stay in the conversation menu. The writing row keeps one job: the message.
  let boardReady=false;
  function showTurn(){
    const ready=boardReady || !!(currentGame?.status==="active" && currentGame.turn);
    for(const btn of mediaLaunchers)btn.classList.toggle("pair-turn",ready);
  }
  box.addEventListener("boardturn",e=>{boardReady=e.detail;showTurn();});
  // Keep the original music picker wired, without two similar rows in the tray.
  if(musicOption)musicOption.hidden=true;
  const first=menu.querySelector(".attach-options .attach-option");
  if(first && first!==duel)first.after(duel);
  // The same launcher replaces the old single game entry. The game and
  // shared music pickers still own all of their menus and permissions.
  window.OrysaBoards.restart=game=>{
    if(!locked&&!busy&&box.isConnected&&!document.hidden&&!hub.open)
      window.OrysaBoards.offer?.({hub,body,view,warning},game);
  };
  function home(trigger){
    view("home",title,trigger);
    el(body,"p","pair-with",peer);
    const media=el(body,"div","pair-media");
    const open=el(media,"button","pair-current");
    open.onclick=()=>options();
    el(body,"h3","pair-games-title",t("Ігри","Games"));
    const grid=el(body,"div","pair-grid");
    function card(key,label,detail,fn){
      const btn=el(["youtube","link","radio"].includes(key)?media:grid,"button","pair-card");
      btn.dataset.activity=key;
      const art=el(btn,"span","pair-art");
      art.setAttribute("aria-hidden","true");
      if(key==="four") {
        for(const color of "0121112222201110")el(art,"i","n"+color);
      } else if(key==="radio"){
        for(const h of [13,23,36,22,45,61,37,18,42,29,12])el(art,"i","").style.height=h+"px";
      } else if(key==="youtube"){
        el(art,"i","").innerHTML=icon("play");
      } else if(key==="link"||key==="resolve"){
        art.innerHTML=icon(key);
      } else { for(let i=0;i<4;i++)el(art,"i",""); }
      if(key!=="link" && key!=="resolve")window.Orysa3D?.miniature(art,key);
      el(btn,"strong","",label);
      el(btn,"small","",detail);
      btn.onclick=fn;
    }
    card("four",t("Чотири в ряд","Four in a row"),fourLabel(),()=>{
      hub.close();document.dispatchEvent(new Event("orysa:open-four"));
    });
    card("duel",t("Рикошет","Ricochet"),t("По 6 пострілів","6 shots each"),()=>{hub.close();openPearl();});
    card("resolve",t("Вирішити спір","Settle a dispute"),t("Обрати разом","Decide together"),()=>{
      hub.close();
      document.dispatchEvent(new CustomEvent("orysa:resolve"));
    });
    card("youtube","YouTube",t("Дивитися разом","Watch together"),()=>watch());
    card("link",directTitle,t("Будь-яке публічне відеопосилання","Any public video link"),directVideo);
    card("radio",t("Радіо","Radio"),t("Соло або вдвох","Solo or together"),music);
    syncMedia();
    window.OrysaBoards.offer?.({hub,body,view,warning,grid});
    if(musicOption) {
      const more=el(media,"button","pair-other pair-track-entry");
      more.innerHTML=icon("music");
      el(more,"span","",t("Додати трек","Add track"));
      el(more,"small","","Spotify · Apple Music");
      more.insertAdjacentHTML("beforeend",icon("next"));
      more.onclick=()=>{hub.close();musicOption.click();};
    }
  }
  // Update only the media tiles on a remote invitation or a station change.
  // Rebuilding the games would lose focus and reset the selected mode.
  function syncMedia(){
    if(!hub.open||panel!=="home")return;
    const current=body.querySelector(".pair-current");
    if(!current)return;
    current.hidden=!room;
    body.querySelector('[data-activity="youtube"]').hidden=!!room;
    body.querySelector('[data-activity="link"]').hidden=!!room;
    body.querySelector('[data-activity="radio"]').hidden=!!(local&&live(room));
    if(!room)return;
    const key=room.session+":"+name(room);
    if(current.dataset.session===key)return;
    current.dataset.session=key;
    current.innerHTML=icon(room.kind==="link"?"link":isVideo(room)?"youtube":"radio");
    const copy=el(current,"span","");
    el(copy,"strong","",name(room));
    el(copy,"small","",t("До сеансу","Session controls"));
  }
  function fourLabel(){
    return currentGame?.status==="active" ? currentGame.turn?t("Твій хід","Your turn"):t("Гра триває","In progress"):
      t("По черзі · 1 на 1","Take turns · 1v1");
  }
  document.addEventListener("orysa:four-state",({detail})=>{
    currentGame=detail;
    const label=hub.querySelector('[data-activity="four"] small');
    if(label) label.textContent=fourLabel();
    showTurn();
  });
  function inviteButton(fn) {
    const button=el(body,"button","pair-primary together-invite",t("Запросити","Invite"));
    button.disabled=busy;
    button.onclick=fn;
    return button;
  }
  function invitation(data){
    const key=JSON.stringify(data);
    if(pendingInvite?.key!==key)pendingInvite={key,client_id:newMessageId()};
    send("invite",{...data,client_id:pendingInvite.client_id});
  }
  function videoForm(url,placeholder,description) {
    const form=el(body,"form","pair-form");
    const label=el(form,"label","",t("Посилання на відео","Video link"));
    const input=el(label,"input","together-url");
    input.type="text"; input.value=url;
    input.autocapitalize="none";
    input.addEventListener("paste",event=>{
      const raw=event.clipboardData?.getData("text/plain");
      const link=window.OrysaVideo.pasted(raw);
      if(!link)return;
      event.preventDefault();
      input.value=link.url;
      input.dispatchEvent(new Event("input"));
    });
    input.inputMode="url";input.autocomplete="off";input.placeholder=placeholder;
    input.required=true;input.maxLength=2048;input.spellcheck=false;
    el(form,"p","pair-help",description);
    if(navigator.clipboard?.readText){
      const paste=el(form,"button","pair-paste",t("Вставити","Paste"));
      label.append(paste);
      paste.onclick=async()=>{
        try{const raw=await navigator.clipboard.readText();input.value=window.OrysaVideo.pasted(raw)?.url||raw.trim();input.dispatchEvent(new Event("input"));input.focus();}
        catch{input.focus();warning.textContent=t("Встав посилання в поле.","Paste the link in the field.");}
      };
    }
    const submit=inviteButton(()=>form.requestSubmit());
    submit.textContent=t("Запросити до перегляду","Invite to watch");
    return {form,input};
  }
  function youtube(url="",mid=null,trigger) {
    view("youtube",t("YouTube удвох","YouTube together"),trigger);
    const {form,input}=videoForm(url,"https://youtu.be/…",
      t("Коли друг приєднається, натисни ▶ для спільного старту. Деякі відео доступні лише на YouTube.","When your friend joins, tap ▶ to start together. Some videos play only on YouTube."));
    form.onsubmit=e=>{
      e.preventDefault();
      const link=window.OrysaVideo.pasted(input.value);
      if(link && link.kind!=="youtube"){directVideo(link.url);return;}
      const value=link?.url||input.value.trim();
      if(!possibleVideo(value)) {warning.textContent=t("Потрібне HTTPS-посилання на одне відео YouTube.","Use an HTTPS link to one YouTube video.");return;}
      invitation({kind:"youtube",url:value,...(value===url&&mid?{id:mid}:{})});
    };
  }
  // The same link classifier is used for preview and a joined session.
  function directSource(raw){return window.OrysaVideo?.source(raw)?.url || "";}
  const openOriginal=t("Відкрити оригінал","Open original");
  const externalMode = s => s?.kind==="link" && window.OrysaVideo?.source(s.src)?.kind==="external";
  function directVideo(prefill){
    if(room)return options();
    view("link",directTitle);
    const draft=document.getElementById("reply-box")?.value.trim()||"";
    const {form,input}=videoForm(typeof prefill==="string"?prefill:window.OrysaVideo.pasted(draft)?.url||"","https://…",
      t("Встав посилання на YouTube, TikTok, Vimeo, відеофайл, трансляцію або сайт. Якщо джерело не підтримує плеєр, відкриємо оригінал. Не надсилай приватні посилання.",
        "Paste a YouTube, TikTok, Vimeo, video file, stream or website link. If the source cannot play here, open the original. Do not share private links."));
    const check=el(form,"button","pair-option pair-preview",t("Переглянути перед запрошенням","Preview before inviting"));
    const frame=el(form,"div","pair-preview-frame");
    frame.hidden=true;
    const route=el(form,"div","pair-help");
    form.insertBefore(route,check);
    function refreshSource(){
      stopPreview();
      warning.replaceChildren();
      route.replaceChildren();
      const link=window.OrysaVideo.pasted(input.value);
      route.hidden=!link;
      check.hidden=link?.kind==="external";
      if(!link)return;
      const site=new URL(link.url).hostname;
      if(link.kind==="external"){
        el(route,"span","",t("Без синхронізації · ","No sync · "));
        external(route,link.url,t("Відкрити ","Open ")+site);
      }else{
        route.textContent=site;
      }
    }
    input.oninput=refreshSource;
    refreshSource();
    function source(){
      const src=window.OrysaVideo.pasted(input.value);
      if(!src)warning.textContent=t("Встав публічне HTTPS-посилання без приватних ключів або пароля.","Paste a public HTTPS link without private keys or passwords.");
      return src;
    }
    check.onclick=()=>{
      if(busy||document.hidden||locked)return;
      stopPreview();
      warning.replaceChildren();
      const link=source();
      if(!link)return;
      if(link.kind==="external"){
        warning.textContent=t("Це посилання відкриється на сайті. Автоматичної синхронізації немає. ","This link opens on its original site. Automatic synchronization is unavailable. ");
        external(warning,link.url,openOriginal);
        return;
      }
      external(warning,link.url,openOriginal);
      frame.hidden=false;
      check.hidden=true;
      const demo=window.OrysaVideo.linked(frame,{src:link.url},link.start||0,{
        canPlay:()=>hub.open&&!document.hidden&&!locked,
        onControl:()=>{},
        onStatus:code=>{
          if(!["error","unsupported","external","slow"].includes(code)||!frame.isConnected||check.hidden===false)return;
          stopPreview();
          warning.textContent=t("Відео не відтворюється в Orysa. ","This video cannot play in Orysa. ");
          external(warning,link.url,openOriginal);
        }
      });
      preview={destroy(){demo.destroy();frame.hidden=true;check.hidden=false;}};
    };
    form.onsubmit=e=>{
      e.preventDefault();
      const link=source();
      if(!link)return;
      if(link.kind==="youtube") {
        const url="https://youtu.be/"+link.id+(link.start?"?t="+link.start/1000:"");
        invitation({kind:"youtube",url});
      } else invitation({kind:"link",url:link.url});
    };
  }
  function music(){
    if(!window.OrysaRadio)return radioLinks();
    stopPreview();
    hub.close();
    window.OrysaRadio.open();
  }
  document.addEventListener("orysa:radio-links",radioLinks);
  function radioLinks(){
    if(locked||busy||document.hidden)return;
    view("radio-links",t("Поділитися радіо","Share radio"));
    const mixes=el(body,"div","pair-stations");
    for(const [station,[title,genre]] of Object.entries(stations)){
      const line=el(mixes,"div","pair-station");
      const choice=el(line,"button","pair-choice",title+" · "+genre);
      choice.dataset.station=station;
      choice.onclick=()=>{
        if (room) return options();
        view("station",title);
        el(body,"p","pair-help",t("Коли друг приєднається, увімкни музику для обох.",
          "Once your friend joins, start the music for both of you."));
        inviteButton(()=>invitation({kind:"radio",station}));
      };
    }
    const rows=el(body,"div","pair-links");
    for(const [url,label] of links){
      const line=el(rows,"div","pair-link");
      external(line,url,label);
      const share=el(line,"button","pair-icon pair-share");
      glyph(share,"send",t("Поділитися · ","Share · ")+label);
      share.onclick=()=>shareStation(url);
    }
  }
  function inviteLive(station){
    if(locked||busy||document.hidden||!air?.isLive(station))return;
    if(room)return options();
    invitation({kind:"radio",station});
  }
  document.addEventListener("orysa:invite-radio",e=>inviteLive(e.detail));
  document.addEventListener("orysa:radio-controls",()=>{if(live(room)&&local)options();});
  function shareStation(url){
    if(!links.has(url))return;
    view("station",links.get(url));
    el(body,"p","pair-help",t("У чат надійде посилання. Кожен слухає ефір на сайті станції.","Share a link in the chat. Each person listens on the station’s site."));
    external(body,url,links.get(url));
    const share=el(body,"button","pair-primary pair-send-station",t("Надіслати посилання","Send link"));
    const request={body:url,client_message_id:newMessageId()};
    share.onclick=async()=>{
      if(locked || share.disabled)return;
      share.disabled=true;
      try{
        const r=await postJson(menu.closest("form").getAttribute("action"),request,AbortSignal.timeout(12000));
        if(locked)return;
        if(!r.ok||!Number.isSafeInteger(r.id))throw new Error();
        if(body.contains(share))hub.close();
        box.dispatchEvent(new CustomEvent("chatattachment",{detail:r.id}));
      }catch(err){
        if(body.contains(share))warning.textContent=err.rejected?err.message:T.chatUnconfirmed;
      }finally{share.disabled=false;}
    };
  }

  const dock=el(header,"section","together-bar");
  dock.setAttribute("aria-label",title);
  dock.hidden=true;
  const row=el(dock,"div","pair-line");
  const eq=el(row,"span","pair-eq");
  eq.setAttribute("aria-hidden","true");
  for(let i=0;i<4;i++)el(eq,"i","");
  const info=el(row,"button","pair-about");
  const art=el(info,"i","pair-album");
  const track=el(info,"span","pair-info");
  const heading=el(track,"strong","");
  const desc=el(track,"small","");
  const song=el(track,"small","pair-live-song");
  song.hidden=true;
  const listeners=el(info,"span","pair-listeners");
  listeners.setAttribute("aria-hidden","true");
  for(const src of [box.dataset.selfPhoto,header.querySelector(".chat-portrait img")?.getAttribute("src")]){
    const badge=el(listeners,"b","");
    if(!src)continue;
    const photo=el(badge,"img","");
    photo.alt="";
    photo.loading="lazy";
    photo.addEventListener("error",()=>photo.remove(),{once:true});
    photo.src=src;
  }
  const play=el(row,"button","pair-icon together-play");
  const nextStation=el(row,"button","pair-icon pair-next-station");
  glyph(nextStation,"next",t("Наступна станція для обох","Next station for both"));
  // Keep the last gesture separate from the confirmed room version. Start
  // the first stream in the tap and collapse a burst into one trailing tune.
  let tuneTarget="", tuneTimer=0, lastTune=-Infinity;
  function resetTune(){
    clearTimeout(tuneTimer);
    tuneTimer=0;
    tuneTarget="";
  }
  function flushTune(){
    tuneTimer=0;
    if(!tuneTarget||!local||!live(room)||locked||document.hidden)return;
    const station=tuneTarget;
    if(!busy && station===room.station)resetTune();
    const radio=window.OrysaRadio;
    if(radio.station!==station)radio.tuneLive(station,true);
    else liveStatus();
    if(!busy && tuneTarget)send("tune",{station});
  }
  function selectLive(station){
    if(!local||!live(room)||locked||document.hidden||(busy&&!tuneTarget))return;
    if(!air.isLive(station)||station===(tuneTarget||room.station))return;
    clearTimeout(tuneTimer);
    tuneTarget=station;
    setListening(false,true);
    const stamp=now(), repeat=stamp-lastTune<140;
    lastTune=stamp;
    if(repeat){
      render();
      tuneTimer=setTimeout(flushTune,85);
    }else flushTune();
  }
  function tune(dir){
    if(live(room) && (dir===1||dir===-1))selectLive(air.step(tuneTarget||room.station,dir));
  }
  nextStation.onclick=()=>tune(1);
  air?.swipe(row,tune);
  document.addEventListener("orysa:tune-radio",e=>tune(e.detail));
  const join=el(row,"button","together-join");
  const end=el(row,"button","pair-icon together-end");
  glyph(end,"close",t("Вийти або завершити","Leave or end"));
  const mount=el(dock,"div","pair-mount");
  const alert=el(dock,"div","pair-fallback");
  mount.hidden=alert.hidden=true;
  const now=()=>performance.now();
  // Keep the same consented media element and chat composer across layouts.
  const stage=el(dock,"div","view-stage");
  stage.hidden=true;
  const rail=el(dock,"div","view-rail");
  rail.hidden=true;
  const captions=el(dock,"div","view-lines");
  captions.hidden=true;
  const modes=["mini","wide","cinema","full"];
  const form=document.querySelector("main .message-form");
  const main=header.closest("main");
  let mode="", reversed=false, radioStrip, previous="mini", drag, suppress=0;
  const viewIcons={
    "⛶":"M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",
    "⌄":"M5 9l7 7 7-7",
    "▣":"M21 10V4H3v16h6 M11 12h11v8H11z",
    "⇄":"M3 8h17l-4-4M21 16H4l4 4",
    "✎":"M4 4h16v12h-9l-6 4v-4H4z"
  };
  function viewIcon(symbol){
    return symbol?'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="'+viewIcons[symbol]+'"/></svg>':"";
  }
  function control(parent,key,label,symbol,fn){
    const b=el(parent,"button","view-"+key);
    b.innerHTML=viewIcon(symbol);
    b.title=label;
    b.setAttribute("aria-label",label);
    // A browser may eat the compatibility click immediately after a swipe.
    // Commit on touch release, retaining click for keyboard and mouse.
    let touch, release=-Infinity;
    if(key!=="handle"){
      b.addEventListener("pointerdown",e=>{
        touch=e.isPrimary && e.pointerType==="touch"?e:null;
      });
      // Do not retarget the compatibility click to a newly exposed control.
      b.addEventListener("touchend",e=>{if(e.cancelable)e.preventDefault();},{passive:false});
      b.addEventListener("pointercancel",()=>{touch=null;});
      b.addEventListener("pointerup",e=>{
        const start=touch;
        touch=null;
        if(start?.pointerId!==e.pointerId || Math.hypot(e.clientX-start.clientX,e.clientY-start.clientY)>12)return;
        release=now();
        fn();
      });
    }
    b.onclick=e=>{if(!e.detail || now()-release>500)fn();};
    return b;
  }
  const swap=control(rail,"swap",t("Поміняти місцями","Swap positions"),"⇄",()=>layout(mode,!reversed));
  const handle=control(rail,"handle",t("Змінити розмір","Resize"),"",()=>layout(modes[modes.indexOf(mode)+1]||"mini"));
  control(rail,"float",t("Плаваюче вікно","Floating player"),"▣",()=>layout("float"));
  const feedButton=control(rail,"feed",t("Гортати вдвох","Scroll together"),"",()=>{
    if(room?.kind==="clip" && room.peerJoined && local && !locked)
      location.assign("/watch?duo="+encodeURIComponent(box.dataset.pollUser)+"&pair="+room.id);
  });
  feedButton.textContent=t("Стрічка ∞","Feed ∞");
  feedButton.hidden=true;
  const expand=control(row,"expand",t("На весь екран","Full screen"),"⛶",()=>layout(mode==="full"?previous:"full"));
  expand.hidden=true;
  const write=control(rail,"write",t("Написати повідомлення","Send a message"),"✎",()=>{
    const open=main.classList.toggle("view-writing");
    write.setAttribute("aria-expanded",String(open));
    if(open)form.querySelector("textarea[name=body]")?.focus();
    else form.querySelector("textarea[name=body]")?.blur();
  });
  const grip=el(stage,"div","view-grip");
  control(grip,"return",t("Згорнути","Collapse"),"⌄",()=>layout("mini"));
  el(grip,"span","","━");
  control(grip,"grow",expand.title,"⛶",()=>layout("full"));
  const lines=new MutationObserver(updateLines);
  function updateLines(){
    captions.replaceChildren();
    if(mode!=="full")return;
    for(const p of [...box.querySelectorAll(".bubble-row[id] > .bubble > p")].filter(p=>p.getClientRects().length).slice(-2)){
      el(captions,"div",p.closest(".mine")?"mine":"",p.textContent.slice(0,180));
    }
  }
  function clampFloat(x,y){
    const v=window.visualViewport, w=v?.width||innerWidth, h=v?.height||innerHeight;
    stage.style.left=Math.max(6,Math.min(x,w-stage.offsetWidth-6))+"px";
    stage.style.top=Math.max(6,Math.min(y,h-stage.offsetHeight-form.offsetHeight-18))+"px";
  }
  function resized(){
    if(mode==="float")clampFloat(stage.offsetLeft,stage.offsetTop);
    if(mode==="full"){
      main.style.setProperty("--view-height",(window.visualViewport?.height||innerHeight)+"px");
      main.style.setProperty("--view-top",(window.visualViewport?.offsetTop||0)+"px");
    }
  }
  function layout(next,flip=reversed,animate=true){
    const old=mode;
    const nodes=[stage,row,radioStrip,rail].filter(Boolean);
    const before=nodes.map(n=>n.getBoundingClientRect());
    if(next==="full" && old!=="full")previous=old||"mini";
    mode=next;
    reversed=flip;

    if(next!=="full")main.classList.remove("view-writing");
    main.classList.toggle("view-full",next==="full");
    write.hidden=captions.hidden=next!=="full";
    write.setAttribute("aria-expanded",String(main.classList.contains("view-writing")));
    lines.disconnect();
    if(next==="full")lines.observe(box,{childList:true,subtree:true,characterData:true});
    updateLines();
    expand.title=next==="full"?t("Назад до чату","Back to chat"):t("На весь екран","Full screen");
    expand.setAttribute("aria-label",expand.title);
    expand.innerHTML=viewIcon(next==="full"?"⌄":"⛶");
    stage.hidden=rail.hidden=expand.hidden=!next;
    if(mode!=="float"){stage.style.removeProperty("left");stage.style.removeProperty("top");}
    if(!next){
      if(radioStrip?.parentNode===dock)header.append(radioStrip);
      if(dock.moveBefore)dock.moveBefore(mount,alert);
      else dock.insertBefore(mount,alert);
      delete dock.dataset.view;
      dock.classList.remove("view-flipped");
      radioStrip=null;
      return;
    }
    dock.dataset.view=mode;
    dock.classList.toggle("view-flipped",flip);
    if(mode==="float" && old!=="float"){
      clampFloat(innerWidth,innerHeight);
      // A mini player can still measure 1px until the new layout is painted.
      requestAnimationFrame(()=>{if(mode==="float" && !drag)resized();});
    }
    else resized();
    if(!animate || !old || matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    nodes.forEach((n,i)=>{
      const a=before[i],b=n.getBoundingClientRect();
      if(!a.width||!b.width||!a.height||!b.height)return;
      n.animate([{transformOrigin:"0 0",transform:"translate("+(a.left-b.left)+"px,"+(a.top-b.top)+"px) scale("+a.width/b.width+","+a.height/b.height+")"},
        {transformOrigin:"0 0",transform:"none"}],{duration:260,easing:"cubic-bezier(.2,.8,.25,1)"});
    });
  }
  function beginViews(){
    if(dock.parentNode!==header||mode)return;
    radioStrip=header.querySelector(".radio-mini");
    if(radioStrip)dock.append(radioStrip);
    if(stage.moveBefore)stage.moveBefore(mount,null);
    else stage.append(mount);
    layout("mini");
  }
  function finishViews(){if(mode)layout("");}
  for(const surface of [rail,grip]){
    surface.addEventListener("pointerdown",e=>{
      if(!e.isPrimary||e.button!==0||e.target.closest("button:not(.view-handle)") || surface===rail&&!e.target.closest(".view-handle"))return;
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,left:stage.offsetLeft,top:stage.offsetTop};
      e.target.setPointerCapture(e.pointerId);
    });
    surface.addEventListener("pointermove",e=>{
      if(drag?.id!==e.pointerId||surface!==grip)return;
      clampFloat(drag.left+e.clientX-drag.x,drag.top+e.clientY-drag.y);
    });
    surface.addEventListener("pointercancel",()=>{drag=null;});
    surface.addEventListener("pointerup",e=>{
      if(drag?.id!==e.pointerId)return;
      const x=e.clientX-drag.x,y=e.clientY-drag.y;
      drag=null;
      if(surface===grip||!mode||Math.max(Math.abs(x),Math.abs(y))<24)return;
      suppress=now()+400;
      if(Math.abs(x)>Math.abs(y)){
        if(radioStrip&&!radioStrip.hidden && ["mini","wide","cinema"].includes(mode))layout(mode,!reversed);
      }else layout(modes[Math.max(0,Math.min(3,modes.indexOf(mode)+Math.sign(y)))]);
    });
    surface.addEventListener("click",e=>{
      if(e.target.closest(".view-handle")&&e.detail&&now()<suppress){e.preventDefault();e.stopImmediatePropagation();}
    },true);
  }
  document.addEventListener("keydown",e=>{
    if(e.key!=="Escape"||!mode||document.querySelector("dialog[open]"))return;
    if(main.classList.contains("view-writing"))write.click();
    else if(mode!=="mini")layout(mode==="full"?previous:"mini");
  });
  window.visualViewport?.addEventListener("resize",resized);
  window.visualViewport?.addEventListener("scroll",resized);
  window.addEventListener("orysa:depart",()=>{
    lines.disconnect();
    window.visualViewport?.removeEventListener("resize",resized);
    window.visualViewport?.removeEventListener("scroll",resized);
  },{once:true});
  function position(){return room? Math.round(room.position+(room.playing?Math.max(0,now()-sample):0)):0;}
  function clock(seconds=Math.floor(position()/1000)){
    return Math.floor(seconds/60)+":"+String(seconds%60).padStart(2,"0");
  }
  // Report only audible playback in a room this tab explicitly joined.
  // Serialize transitions, so a delayed heartbeat cannot undo a later pause.
  let listener="", heartbeat=0, nextBeat=0, reports=Promise.resolve();
  let departing=false,startingLive=false;
  function reportLive(active){
    const {id,session,version,station}=room;
    const data={action:"listening",id,session,version,station,listener,active};
    reports=reports.then(async()=>{
      if(active && (listener!==data.listener||room?.session!==session||!heartbeat))return;
      try{
        await postJson(path,data,AbortSignal.timeout(6000));
      }catch(err){
        if(active && room?.session===session && [403,409,423].includes(err.status)){
          box.dispatchEvent(new Event("chatrefresh"));
        }
      }
    });
  }
  function scheduleBeat(due=now()+10000){
    nextBeat=due;
    heartbeat=setTimeout(()=>{
      reportLive(true);
      scheduleBeat();
    },Math.max(0,due-now()));
  }
  function setListening(on,removed=false){
    if(!!heartbeat===on)return;
    if(on)scheduleBeat();
    else{
      clearTimeout(heartbeat);
      heartbeat=nextBeat=0;
    }
    if(!removed)reportLive(on);
  }
  function liveStatus(){
    if(!live(room)||!local)return;
    if(!tuneTarget)setListening(window.OrysaRadio.liveState==="playing");
    render();
  }
  document.addEventListener("orysa:live-status",liveStatus);
  function stopLocal(removed=false){
    activated++;
    resetTune();
    lastTune=-Infinity;
    if(listener){
      setListening(false,removed);
      listener="";
      window.OrysaRadio.stopSharing();
    }
    clearTimeout(launch);
    videoState="";
    player?.destroy();
    if(player && listening && !isVideo(room))air.visualize(null,false);
    player=null;listening=false;local="";muted=false;
    mount.hidden=alert.hidden=true;
    mount.replaceChildren();alert.replaceChildren();finishViews();
    clearInterval(timer);
  }
  function status(){
    if(!room)return;
    if(live(room)){
      const state=local?window.OrysaRadio.liveState:"idle";
      const playing=state==="playing";
      const firstName=Array.from(peer.split(/\s+/)[0]);
      const person=firstName.length>10?firstName.slice(0,9).join("")+"…":firstName.join("");
      const line=tuneTarget?t("Перемикання…","Tuning…"):
        state==="error"?t("Збій ефіру · повторити","Offline · retry"):
        state==="blocked"?t("Натисни ▶ для звуку","Tap ▶ for audio"):
        state==="loading"?t("Підключення…","Connecting…"):
        room.peerListening ? playing?t("Слухаєте разом","Listening together"):
          t(person+" слухає",person+" is listening"):
        playing?t("Ти слухаєш","You're listening"):local?t("На паузі","Paused"):t("Запрошення в ефір","Live invitation");
      const compact=playing&&!tuneTarget;
      dock.classList.toggle("on-air",compact);
      const caption=compact?(room.peerListening?t("Разом","Together"):t("Ефір","Live")):line;
      if(desc.textContent!==caption)desc.textContent=caption;
      desc.classList.remove("pair-countdown");
      const title=playing&&!tuneTarget?window.OrysaRadio.liveTitle:"";
      song.hidden=!title;
      info.title=[heading.textContent,line,title,t("Керування сеансом","Session controls")].filter(Boolean).join(" · ");
      if(song.textContent!==title)song.textContent=title;
      return;
    }
    song.hidden=true;
    const seconds=local && room.playing && Math.ceil((sample-now())/1000);
    desc.classList.toggle("pair-countdown",seconds>0);
    const subtitle=missing(room)?reloadHint:!local&&room.kind==="clip"&&room.joined?t("Повернись до перегляду","Resume watching"):
      !local?t("Запрошення в чаті","Invitation in chat"):
      !room.peerJoined?t("Чекаємо на приєднання","Waiting for friend"):
      seconds>0?t("Старт за "+seconds+" с","Starting in "+seconds+"s"):
      room.playing && ["buffering","slow"].includes(videoState)?t("Відео завантажується…","Loading video…"):
      videoState==="blocked" && room.playing?t("Натисни ▶ у відео","Tap ▶ in video"):
      externalMode(room)?t("Перегляд на сайті","Watch on original site"):
      ["unsupported","error"].includes(videoState)?t("Відео недоступне","Video unavailable"):
      (room.playing?t("Разом","Together"):t("На паузі","Paused"))+" · "+clock();
    if(desc.textContent!==subtitle)desc.textContent=subtitle;
  }
  function render(){
    syncShortcut();
    syncMedia();
    dock.hidden=!room;
    if(!room)return;
    feedButton.hidden=!(room.kind==="clip" && room.peerJoined && local);
    const youtube=isVideo(room);
    const radio=live(room);
    const active=radio?!!local && ["playing","loading"].includes(window.OrysaRadio.liveState):room.playing;
    art.dataset.track=youtube?room.kind:radio?"live":room.station;
    dock.classList.toggle("pair-cinema",room.kind==="clip"||room.kind==="link");
    if(radio)air.tint(dock,tuneTarget||room.station);
    nextStation.hidden=!radio||!local;
    nextStation.disabled=busy&&!tuneTarget;
    art.classList.toggle("pair-playing",radio ? !!heartbeat||room.peerListening : !!local && room.playing);
    const audible=!youtube && !!local && (radio ? !!heartbeat : room.playing);
    dock.classList.toggle("local-music",audible);
    dock.classList.toggle("duet",audible && (radio ? room.peerListening : room.peerJoined));
    dock.classList.toggle("pair-broadcast",radio);
    heading.textContent=tuneTarget?air.stations[tuneTarget].name:name(room);
    info.title=t("Керування сеансом","Session controls");
    play.hidden=!local || !radio&&!room.peerJoined || externalMode(room);
    const label=radio ? active?t("Пауза в мене","Pause here"):t("Слухати ефір","Play live"):
      room.playing?t("Пауза","Pause"):youtube?t("Почати разом","Start together"):t("Відтворити","Play");
    glyph(play,active?"pause":"play",label);
    play.disabled=busy&&!tuneTarget;
    join.hidden=!!local;
    join.disabled=busy;
    if(room.kind==="clip"){
      const card=document.getElementById("msg-"+room.id)?.querySelector(".pair-clip");
      if(card)card.disabled=busy;
    }
    join.textContent=missing(room)?reloadLabel:radio?t("Слухати","Listen"):room.joined?t("Відкрити","Open"):t("Приєднатися","Join");
    status();
  }
  function videoLink(container){
    if(room.kind==="link"){
      const url=directSource(room.src);
      if(url)external(container,url,openOriginal);
      return;
    }
    if(room.kind!=="youtube")return;
    external(container,"https://www.youtube.com/watch?v="+room.video+"&t="+Math.floor(position()/1000)+"s",t("Відкрити на YouTube","Open on YouTube"));
  }
  function options(quit=false,trigger){
    if(!room)return home(trigger);
    view("options",name(room),trigger);
    const session=room.session;
    const safe=fn=>()=>{ if(room?.session===session)fn();else hub.close(); };
    if(quit){
      el(body,"p","pair-help",t("Завершити сеанс для обох? Повідомлення залишиться в чаті.","End this session for both? The message stays in the chat."));
      el(body,"button","pair-primary together-confirm",t("Завершити для обох","End for both")).onclick=safe(()=>send("end"));
      if(room.peerJoined && local) el(body,"button","pair-option",live(room)?t("Вийти лише мені","Leave on my side"):t("Вийти й поставити на паузу","Leave and pause")).onclick=safe(()=>send("leave"));
      return;
    }
    el(body,"p","pair-help",missing(room)?reloadHint:live(room)?t("Гортайте станції свайпом по плеєру вгорі. Обоє бачите, хто слухає, і можете змінювати станції. Пауза діє лише в тебе.","Swipe the player at the top to tune. Both of you can see who's listening and change stations. Pause affects only you."):externalMode(room)?t("Відкрийте відео на сайті. Синхронізація не підтримується.","Open the video on its original site. Synchronization is unavailable."):t("Спільний час","Shared time")+" · "+clock());
    if(live(room)&&local && window.OrysaRadio.liveTitle)el(body,"p","pair-help",window.OrysaRadio.liveTitle);
    if(room.kind==="link"){
      const url=directSource(room.src);
      if(!url){warning.textContent=t("Посилання недоступне.","Link unavailable.");return;}
      el(body,"p","pair-help pair-source",t("Сайт відео · ","Video site · ")+new URL(url).hostname);
      if(!local)el(body,"p","pair-help",t("Коли приєднаєшся, твій пристрій з’єднається із цим сайтом.","Joining connects your device to this site."));
    }
    if(missing(room)){
      el(body,"button","pair-primary",reloadLabel).onclick=safe(()=>location.reload());
    }else if(!local){
      el(body,"button","pair-primary",live(room)?t("Слухати разом","Listen together"):t("Приєднатися","Join")).onclick=safe(()=>send("join"));
    }else if(live(room)){
      el(body,"button","pair-primary",play.title).onclick=safe(()=>{hub.close();play.click();});
      const actions=el(body,"div","pair-seek");
      for(const dir of [-1,1]){
        const label=dir<0?t("Попередня","Previous"):t("Наступна","Next");
        el(actions,"button","pair-option",label).onclick=safe(()=>{hub.close();tune(dir);});
      }
      const choices=el(body,"details","pair-live pair-station-list");
      el(choices,"summary","",t("Усі станції","All stations")).insertAdjacentHTML("beforeend",icon("next"));
      for(const key of air.keys){
        if(air.stations[key].personal)continue;
        const station=air.stations[key];
        const item=el(choices,"button","pair-pick-station");
        item.dataset.station=key;
        item.setAttribute("aria-pressed",String(key===(tuneTarget||room.station)));
        air.tint(item,key);
        item.innerHTML=icon("radio");
        const copy=el(item,"span","");
        el(copy,"strong","",station.name);
        el(copy,"small","",station.genre);
        item.onclick=safe(()=>{hub.close();selectLive(key);});
      }
    }else if(room.peerJoined && !externalMode(room)){
      const actions=el(body,"div","pair-seek");
      for(const diff of [-10,10]){
        el(actions,"button","pair-option",(diff>0?"+":"")+diff+t(" с"," s")).onclick=safe(()=>send("seek",{position:Math.max(0,position()+diff*1000)}));
      }
      el(body,"button","pair-option",t("Від початку для обох","Restart for both")).onclick=safe(()=>send("seek",{position:0}));
    }
    if(live(room)){
      const station=air.stations[room.station];
      if(!station.community && station.site){
        external(body,station.site,name(room));
        air.credit(el(body,"p","radio-credit"),room.station);
      }
    }
    else if(isVideo(room))videoLink(body);
    else if(player){
      const mute=el(body,"button","pair-option",muted?t("Увімкнути звук у мене","Unmute here"):t("Вимкнути звук у мене","Mute here"));
      mute.onclick=safe(()=>{muted=!muted;player?.setVolume(muted?0:.72);hub.close();});
    }
    el(body,"button","pair-option pair-danger",t("Завершити…","End…")).onclick=safe(()=>options(true));
  }
  end.onclick=()=>options(true,end);
  info.onclick=()=>options(false,info);
  join.onclick=()=>missing(room)?location.reload():room?.kind==="link"?options(false,join):send("join");
  play.onclick=()=>{
    if(!room||missing(room)||externalMode(room))return;
    if(live(room)){
      const radio=window.OrysaRadio;
      if(["playing","loading"].includes(radio.liveState))radio.pause();
      else radio.playLive(tuneTarget||room.station);
      return;
    }
    if(room.playing)send("pause");
    else send("play",isVideo(room)?{countdown:true}:{});
  };
  function hush(){
    window.OrysaRadio?.pause();
    for(const media of document.querySelectorAll(".conversation audio,.conversation video,.listen-audio")){
      if(!media.paused) media.pause();
    }
    document.querySelector('.music-apple .music-open[aria-expanded="true"]')?.click();
  }
  function videoStatus(code){
    if(!room || !local || !isVideo(room))return;
    if(code==="playing")window.OrysaRadio?.pause();
    videoState=code;
    status();
    alert.replaceChildren();
    const error=["unsupported","error","blocked","manual","slow","external"].includes(code);
    alert.hidden=!error;
    if(error){
      if((code==="blocked"||code==="slow") && room.playing){
        // Retry directly inside the local gesture, never move the peer's clock.
        const resume=el(alert,"button","pair-resume",t("▶ Наздогнати","▶ Catch up"));
        resume.onclick=()=>{if(room?.playing && local && now()>=sample)player?.play(position());};
      }else{
        const label=code==="manual"?t("Натисни ▶ у плеєрі.","Tap ▶ in the player."):code==="external"?t("Відкрий відео на сайті. Спільне керування недоступне.","Watch on the original site. Shared controls are unavailable."):t("Відео недоступне в чаті.","Can't play here.");
        el(alert,"span","",label);
      }
      videoLink(alert);
      if(code==="external")mount.hidden=true;
    }
    if(code==="ended" && !busy && room.playing)send("pause",{position:0});
  }
  function activate(audio=null){
    if(!room?.joined || missing(room) || document.hidden || locked) {audio?.destroy();return;}
    stopLocal();
    local=room.session;
    if(live(room)){
      listener=newMessageId();
      window.OrysaRadio.shareLive();
      return;
    }
    const ticket=activated;
    if(isVideo(room)){
      beginViews();
      mount.hidden=false;
      const direct=room.kind==="link";
      if(direct&&!directSource(room.src)){videoStatus("error");return;}
      const create=direct?window.OrysaVideo.linked:room.kind==="clip"?window.OrysaVideo.local:window.OrysaVideo.create;
      player=create(mount,room.kind==="youtube"?room.video:room,position(),{
        canPlay:()=>activated===ticket && !!room?.peerJoined && !!local && !document.hidden &&
          (!room.playing || now()>=sample),
        onStatus:code=>{if(activated===ticket)videoStatus(code);},
        onControl:(action,ms)=>{
          if(activated!==ticket || busy || !room?.peerJoined || !local || document.hidden)return;
          if(action==="play" && room.playing && now()>=sample){
            // A tap inside YouTube after a blocked start resumes this phone.
            player.seek(position());
            return;
          }
          if(action==="pause" && !room.playing)return;
          send(action,{position:Math.max(0,Math.round(ms))});
        }
      });
    }else player=audio;
    timer=setInterval(status,500);
  }
  // Move the consented player as one unit. Rebuild at the shared clock on
  // browsers without state-preserving DOM moves. Never load on invitation alone.
  window.OrysaBoards.cinema={
    active:()=>room?.kind==="youtube"&&!!player&&!!local&&!locked,
    place(target){
      if(!dock.isConnected)return;
      const dest=target||header;
      if(dock.parentElement===dest)return;
      if(dest!==header && mode)layout("");
      if(dest.moveBefore){
        dest.moveBefore(dock,null);
        if(dest===header && this.active())beginViews();
        return;
      }
      const restore=this.active();
      dest.append(dock);
      if(restore){activate();align(null);}
    },
    bar:dock,suspend
  };
  function align(prev){
    clearTimeout(launch);
    if(!local || !player || !room || document.hidden)return;
    const pos=position();
    const jump=prev && prev.version!==room.version && prev.playing===room.playing;
    if(room.playing){
      // Embedded video needs a visible 200 x 200 surface for a new start.
      if(!listening && room.kind==="youtube" && mode && mode!=="full" &&
         (mode==="mini" || mount.clientHeight<200 || mount.clientWidth<200)){
        layout("cinema",reversed,false);
      }
      const remaining=sample-now();
      if(remaining>0){
        if(listening || videoState==="playing")player.pause(pos);
        if(listening && !isVideo(room))air.visualize(null,false);
        listening=false;
        launch=setTimeout(()=>{align(null);status();},Math.ceil(remaining));
        return;
      }
      if(!listening || jump){
        hush();
        if(jump && listening && isVideo(room))player.seek(pos);
        else player.play(pos);
      }else player.sync(pos);
    }else if(listening || jump){
      if(!listening && isVideo(room)) player.seek(pos);
      else player.pause(pos);
    }
    if(listening!==room.playing && !isVideo(room))air.visualize(room.station,room.playing);
    listening=room.playing;
  }
  function apply(next,start,consent=false,audio=null){
    if(!next && !room){audio?.destroy();return;}
    const prev=room, same=prev && prev.session===next?.session;
    const switched=same && local && prev.kind==="clip" && next.clip!==prev.clip;
    if(same && next.version<prev.version){audio?.destroy();return;}
    if(!same || (local && !next.joined) || (missing(next) && !missing(prev))) {
      // The server already cleared presence on leave or session replacement.
      stopLocal(true);
      if(panel==="options" && hub.open)hub.close();
    }
    room=next;
    clearTimeout(expiry);
    if(room){
      if(same&&live(room)&&prev.tuneVersion!==room.tuneVersion){
        if(hub.open&&panel==="options")hub.close();
        if(local&&!tuneTarget){
          // The new station has its own presence. A paused listener stays
          // paused until they deliberately press play again.
          setListening(false,true);
          listener=newMessageId();
          if(window.OrysaRadio.station!==room.station)window.OrysaRadio.tuneLive(room.station);
          else liveStatus();
        }
      }
      // Only compare server timestamps to each other. Each device schedules on
      // its own monotonic clock, compensating for half the request round trip.
      const received=now();
      sample=received-Math.min(600,(received-start)/2)+Math.max(0,(room.startsAt??room.now)-room.now);
      const token=room.session;
      expiry=setTimeout(()=>{
        if(room?.session===token){apply(null,now());box.dispatchEvent(new Event("chatrefresh"));}
      },Math.max(0,room.expires-room.now)+50);
      if(switched || (consent && room.joined && !local))activate(audio);
      else audio?.destroy();
    }else audio?.destroy();
    render();
    align(same?prev:null);
    if(!same || consent)decorateAll();
    else if(room.kind==="clip" && (prev.joined!==room.joined || prev.peerJoined!==room.peerJoined))
      decorate(document.getElementById("msg-"+room.id));
  }
  async function send(action,extra={}){
    if(busy || locked || (action!=="invite" && !room))return;
    if(["pause","leave","end"].includes(action))clearTimeout(launch);
    const consent=action==="invite"||action==="join";
    // Drop the previous conversation's portable controls before starting
    // media for this conversation, even if both chose the same station.
    if(consent && !local)document.dispatchEvent(new Event("orysa:join-room"));
    const ticket=activated;
    const payload=action==="invite"?{action,...extra}:
      {action,id:room.id,session:room.session,version:room.version,...extra};
    const station=action==="invite"?extra.station:room?.station;
    const broadcast=consent && air?.isLive(station) && !local;
    const wasLive=broadcast && ["playing","loading"].includes(window.OrysaRadio?.liveState);
    let accepted=false;
    let audio=null;
    const start=now();
    busy=true;warning.textContent="";
    hub.setAttribute("aria-busy","true");
    const invite=body.querySelector(".together-invite");
    if(invite)invite.disabled=true;
    render();
    try{
      if(consent){
        stopPreview();
        if(broadcast){
          // Start in the original tap, not after the network round trip.
          // The peer receives no listening status before the server confirms.
          startingLive=!wasLive;
          window.OrysaRadio.playLive(station);
        }else if(Object.hasOwn(stations,station) && !local) {
          audio=window.OrysaMusic.create(station);
          await audio.unlock();
        }
      }
      if(locked || document.hidden || ticket!==activated)return;
      const result=await postJson(path,payload,AbortSignal.timeout(12000));
      if(locked || ticket!==activated || document.hidden)return;
      if(!result.ok || !("together" in result))throw new Error();
      if(hub.open && (consent || panel==="options"))hub.close();
      const engine=audio;
      audio=null;
      if(action==="tune" && result.together?.station===tuneTarget)resetTune();
      apply(result.together,start,consent,engine);
      accepted=!!local && live(room);
      pendingInvite=null;
      if(result.created)box.dispatchEvent(new CustomEvent("chatattachment",{detail:result.id}));
    }catch(err){
      if(locked || document.hidden)return;
      // Native controls have already moved. Roll back to the last shared
      // frame and let chatrefresh confirm access and playback before resuming,
      // even if the server version didn't change. Never replay the command.
      if(["play","pause","seek"].includes(action) && ticket===activated &&
         (room?.kind==="clip"||room?.kind==="link") && local===payload.session){
        listening=false;
        player?.pause(position());
      }
      if(action==="tune" && ticket===activated && local && live(room)){
        resetTune();
        window.OrysaRadio.tuneLive(room.station);
      }
      let message=t("Не вдалося з’єднатися. Спробуй ще раз.","Check your connection and try again.");
      if(err.status===400)message=t("Перевір посилання й час початку.","Check the link and start time.");
      if(err.status===409)message=t("Сеанс змінився. Перевір панель чату.","Session changed. Check the chat.");
      if(err.status===403)message=t("Ця дія недоступна.","Action unavailable.");
      if(err.name==="NotAllowedError")message=t("Дозволь звук у браузері.","Allow sound in the browser.");
      if(hub.open)warning.textContent=message;
      else showToast(message,"error");
    }finally{
      startingLive=false;
      if(!departing && broadcast && !accepted && !wasLive && window.OrysaRadio?.liveState!=="idle")window.OrysaRadio?.pause();
      audio?.destroy();
      ignoreBefore=now();
      busy=false;
      hub.removeAttribute("aria-busy");
      if(invite)invite.disabled=false;
      if(!locked){
        if(tuneTarget&&!tuneTimer)flushTune();
        render();
        if(!tuneTarget)box.dispatchEvent(new Event("chatrefresh"));
      }
    }
  }
  function possibleVideo(raw){
    return /^https:\/\/(?:(?:www\.)?youtu\.be\/|(?:(?:www\.|m\.|music\.)?youtube\.com|(?:www\.)?youtube-nocookie\.com)\/(?:watch\?|shorts\/|live\/|embed\/))\S+$/i.test(raw);
  }
  function clipCard(button){
    const session=room.session;
    button.classList.add("pair-clip");
    button.disabled=busy;
    const art=el(button,"span","pair-clip-art");
    art.innerHTML=icon(local?"together":"play");
    const copy=el(button,"span","pair-clip-copy");
    const caption=room.host ?
      (room.peerJoined?t("Ви разом","Watching together"):t("Надіслано","Sent")) :
      local||room.joined?t("Разом з ","With ")+peer:t("Запрошує ","Invited by ")+peer;
    el(copy,"span","pair-clip-caption",caption);
    el(copy,"span","pair-clip-action",local?t("Керування","Controls"):
      room.joined?t("Повернутися","Rejoin"):t("Дивитися разом","Watch together"));
    // Use only the authorized edit range. Never probe the media before consent.
    const duration=(room.trimEnd-(room.trimStart||0))/(room.speed||1);
    if(duration>0 && Number.isFinite(duration))
      el(button,"span","pair-clip-time",clock(Math.ceil(duration)));
    button.onclick=()=>{
      if(locked||busy||document.hidden||room?.session!==session)return;
      if(local)options(false,button);
      else send("join");
    };
  }
  function decorate(row){
    const id=Number(row?.id?.slice(4));
    const original=row?.querySelector(".bubble > p");
    if(!original || !id)return;
    const raw=(original.dataset.rawBody??original.textContent).trim();
    const active=room?.id===id;
    const old=row.querySelector(".pair-invite");
    const video=possibleVideo(raw);
    const link=row.querySelector(".pair-station-link");
    if(link && link.href!==raw)link.remove();
    if(links.has(raw) && (!link || link.href!==raw)){
      const anchor=external(original.parentNode,raw,links.get(raw));
      anchor.classList.add("pair-station-link");
      original.after(anchor);
    }
    if(!video&&!active){old?.remove();return;}
    const button=old||document.createElement("button");
    button.type="button";
    button.className="pair-invite";
    if(active && room.kind==="clip"){
      button.replaceChildren();
      clipCard(button);
      if(!old)original.after(button);
      return;
    }
    button.disabled=false;
    button.innerHTML=icon(active&&room.kind==="link"?"link":video || active&&isVideo(room)?"youtube":"radio");
    el(button,"span","",active?(local?t("Керування","Controls"):t("До запрошення","Invitation")):t("Дивитися разом","Watch together"));
    button.onclick=()=>room?options(false,button):video && youtube(raw,id,button);
    if(!old)original.after(button);
  }
  function decorateAll(){box.querySelectorAll(".bubble-row[id]").forEach(decorate);}
  // The normal chat tick clears the pending wake-up timer and coalesces
  // in-flight reads. Flush its first wake-up now, retaining the regular
  // polling cadence and batching any burst of presence events.
  let lastWake=-Infinity;
  window.addEventListener("orysa:message",()=>{
    if(!local||!live(room)||locked||busy||document.hidden||location.search||box.dataset.around)return;
    const stamp=now();
    if(stamp-lastWake<150)return;
    lastWake=stamp;
    box.dispatchEvent(new Event("chatrefresh"));
  });
  box.addEventListener("chatupdate",({detail})=>{
    if(locked || document.hidden)return;
    if(!busy && "together" in detail && detail.pollStart>=ignoreBefore) apply(detail.together,detail.pollStart);
    for(const item of [...(detail.messages||[]),...(detail.changes||[])])decorate(document.getElementById("msg-"+item.id));
  });
  box.addEventListener("messagechange",({detail})=>{
    if(detail.deleted && room?.id===detail.id)apply(null,now());
  });
  function suspend(){
    stopPreview();
    stopLocal();
    render();
    if(room?.kind==="clip")decorate(document.getElementById("msg-"+room.id));
  }
  function deny(){
    locked=true;
    hub.close();hub.remove();
    stopPreview();clearTimeout(expiry);stopLocal();room=null;
    dock.remove();pendingInvite=null;
    box.removeAttribute("data-together");
    box.querySelectorAll(".pair-invite").forEach(n=>n.remove());
  }
  box.addEventListener("chatdenied",deny);
  document.addEventListener("orysa:chat-locked",deny);
  document.addEventListener("visibilitychange",()=>{if(document.hidden)suspend();});
  window.addEventListener("pagehide",suspend);
  window.addEventListener("offline",suspend);
  document.addEventListener("play",({target})=>{
    if(local && target.matches?.(".conversation audio,.conversation video,.listen-audio,.gallery-circle video"))suspend();
  },true);
  document.addEventListener("orysa:ring",()=>{if(local)suspend();});
  document.addEventListener("orysa:radio-play",suspend);
  document.querySelector(".voice-form input[type=file]")?.addEventListener("recordstart",suspend);
  const interruptions=new MutationObserver(()=>{
    if(local && document.querySelector(".note-studio[open],.call-panel[open],.pearl-match,.chat-gallery[open]"))suspend();
  });
  interruptions.observe(document.body,{subtree:true,attributeFilter:["open"]});
  // Only a soft navigation in this window can transfer a joined live tab.
  // The following pagehide still tears down every other local player.
  window.addEventListener("orysa:depart",()=>{
    interruptions.disconnect();
    departing=true;
    // Don't convert an unconfirmed join into private background playback.
    if(startingLive)window.OrysaRadio.pause();
    if(!locked && local && live(room) && listener && window.OrysaRadio?.shared &&
       (!busy||tuneTarget) && !document.hidden){
      window.OrysaTravelRoom={path,account,room,listener,reports,nextBeat,target:tuneTarget};
      setListening(false,true);
      listener=local="";
    }
    locked=true;
    activated++;
  });
  // radio-room runs after the new radio controls have adopted the audio.
  // The server-rendered membership must still refer to this exact session.
  box.addEventListener("orysa:resume-room",event=>{
    const prior=event.detail;
    if(locked || account!==prior.account || path!==prior.path || !room?.joined ||
       room.id!==prior.room.id || room.session!==prior.room.session || !live(room))return;
    event.preventDefault();
    if(room.version<prior.room.version)apply(prior.room,now());
    const sameTune=room.tuneVersion===prior.room.tuneVersion;
    local=room.session;
    listener=sameTune?prior.listener:newMessageId();
    reports=prior.reports;
    if(sameTune && prior.nextBeat)scheduleBeat(prior.nextBeat);
    if(sameTune && prior.target && prior.target!==room.station && air.isLive(prior.target)){
      selectLive(prior.target);
    }else if(window.OrysaRadio.station!==room.station)window.OrysaRadio.tuneLive(room.station);
    liveStatus();
    decorateAll();
  });
  // Only carry the sender's tap across this navigation, never to a recipient
  // or a later visit. The server still owns the room and its access rules.
  const initial=JSON.parse(box.dataset.together||"null");
  let carry=false;
  try {
    const key="orysa:watch:handoff";
    const handoff=JSON.parse(sessionStorage.getItem(key)||"null");
    sessionStorage.removeItem(key);
    carry=!!(initial?.host && initial.joined && isVideo(initial) &&
      handoff?.peer===box.dataset.pollUser && handoff.session===initial.session &&
      handoff.id===initial.id && Math.abs(Date.now()-handoff.at)<30000);
  } catch (_) {}
  apply(initial,now(),carry);
  decorateAll();
  if(location.hash==="#choose-together" && !document.querySelector("dialog[open]")){
    history.replaceState(history.state,"",location.pathname+location.search);
    home();
  }
})();

