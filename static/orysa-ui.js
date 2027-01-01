/* Keep full-screen activities and the four primary tabs in their own layouts. */
(() => {
  const root = document.body;
  const main = document.querySelector("main.container");
  const nav = document.querySelector("header.topbar > .nav");
  if (!main || !nav || root.matches(".broadcast,.watch-page,.call-page,.world-profile,.direct-chat,.group-chat") ||
      document.querySelector('meta[name="orysa-world"]')) return;
  const profile = document.querySelector('.bottom-nav a[href^="/profile/"]');
  if (!profile) return;
  // The existing authenticated poll also announces newly deployed builds.
  // Refresh untouched landing pages only. Once a person starts interacting,
  // leave navigation to them, including on a later return from the background.
  if (["/", "/messages", "/people", "/settings", "/search"].includes(location.pathname)) {
    const build = document.querySelector('meta[name="orysa-version"]')?.content;
    const number = version => /^1\.1\.\d+$/.test(version) ? Number(version.slice(4)) : 0;
    const watch = new AbortController();
    const stop = () => watch.abort();
    for (const type of ["pointerdown", "keydown", "input", "change", "submit", "scroll", "pagehide"]) {
      window.addEventListener(type, stop, {signal:watch.signal, capture:true, passive:true});
    }
    window.addEventListener("orysa:counts", ({detail}) => {
      if (!number(build) || number(detail.version) <= number(build) || document.hidden ||
          location.hash || location.search || scrollY || detail.incoming?.length ||
          document.querySelector("dialog[open],details[open],.incoming-call,[aria-busy=true],#form-error") ||
          document.activeElement !== document.body ||
          [...document.querySelectorAll("audio,video")].some(el => !el.paused || el.srcObject)) return;
      // A mixed-version rollout or cached response must not cause a reload loop.
      try {
        if (sessionStorage.getItem("orysa-refreshed-build") === detail.version) return;
        sessionStorage.setItem("orysa-refreshed-build", detail.version);
      } catch { return; }
      stop();
      location.reload();
    }, {signal:watch.signal});
  }

  const uk = document.documentElement.lang === "uk";
  const label = (ua,en) => uk ? ua : en;
  const create = (tag, cls, text) => {
    const el = document.createElement(tag);
    el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const lines = {
    grid:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    people:"M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Zm4-4a4 4 0 0 1 0 8m2 4c3 1 4 3 4 6",
    groups:"M3 3h14v12H9l-5 4v-4H3ZM21 8v12h-2v2l-5-3h-3",
    trend:"M2 17 9 10l4 4 8-9m-7 0h7v7",
    shop:"M4 8h16l1 13H3L4 8ZM8 10V7a4 4 0 0 1 8 0v3",
    hang:"M9 6a3 3 0 1 1 4 3l-1 1v2l9 5a1.5 1.5 0 0 1-1 3H4a1.5 1.5 0 0 1-1-3l9-5",
    bookmark:"M6 3h12v18l-6-4-6 4Z",
    chat:"M4 3h16v14H9l-5 4Zm5 5h6m-6 4h3",
    settings:"M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0Zm8 10a2 2 0 1 1-4 0 2 2 0 0 1 4 0Z",
    close:"m6 6 12 12M18 6 6 18",
    arrow:"m9 6 6 6-6 6"
  };
  function icon(key) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox","0 0 24 24");
    svg.setAttribute("aria-hidden","true");
    const p = document.createElementNS(ns,"path");
    p.setAttribute("d",lines[key]);
    svg.append(p);
    return svg;
  }
  const links = [
    ["/people","people",label("Люди","People")],
    ["/groups","groups",label("Спільноти","Communities")],
    ["/trending","trend",label("Тренди","Trending")],
    ["/shop","shop",label("Магазин","Shop")],
    [profile.pathname + "#wardrobe","hang",label("Гардероб","Wardrobe")],
    ["/saved","bookmark",label("Збережені дописи","Saved posts")],
    ["/messages/saved/all","chat",label("Збережені повідомлення","Saved messages")],
    ["/settings","settings",label("Налаштування","Settings")]
  ];
  const title = label("Розділи Orysa","Explore Orysa");
  function directory() {
    const list = create("div","ui-links");
    for (const [url,key,text] of links) {
      const a = create("a","ui-route");
      a.href = url;
      if (url === location.pathname) a.setAttribute("aria-current","page");
      a.append(icon(key), create("span","",text));
      list.append(a);
    }
    return list;
  }
  const dlg = create("dialog","ui-dialog");
  dlg.setAttribute("aria-label",title);
  const head = create("div","ui-dialog-head");
  const close = create("button","ui-menu");
  close.type = "button";
  close.setAttribute("aria-label",label("Закрити","Close"));
  close.append(icon("close"));
  head.append(create("h2","",title),close);
  const search = create("input","ui-filter");
  search.type = "search";
  search.autocomplete = "off";
  search.placeholder = label("Знайти розділ","Find a section");
  search.setAttribute("aria-label",search.placeholder);
  const none = create("p","muted",label("Нічого не знайдено","No matches"));
  none.setAttribute("role","status");
  const list = directory();
  function filter() {
    const query = search.value.toLocaleLowerCase().trim();
    for (const link of list.children) link.hidden = !link.textContent.toLocaleLowerCase().includes(query);
    none.hidden = !!list.querySelector("a:not([hidden])");
  }
  search.oninput = filter;
  dlg.addEventListener("keydown", e => {
    if (e.isComposing || e.altKey || e.metaKey || e.ctrlKey) return;
    const matches = Array.from(list.querySelectorAll("a:not([hidden])"));
    if (e.key === "Enter" && e.target === search) matches[0]?.click();
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const items = [search,...matches];
    const index = items.indexOf(e.target);
    const delta = e.key === "ArrowDown" ? 1 : -1;
    items[(Math.max(0,index) + delta + items.length) % items.length].focus();
  });
  dlg.append(head,search,list,none);
  function show() {
    if (document.querySelector("dialog[open]")) return;
    root.append(dlg);
    search.value = "";
    filter();
    dlg.showModal();
    search.focus();
  }
  close.onclick = () => dlg.close();
  dlg.addEventListener("close", () => {
    if (dlg.open) return; // A keyboard shortcut can reopen it before close fires.
    dlg.remove();
  });
  dlg.addEventListener("click",e=>{if(e.target === dlg) dlg.close();});
  document.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.code === "KeyK" && !e.defaultPrevented &&
        !e.target.isContentEditable && !e.target.closest("input,textarea,select")) {
      e.preventDefault();
      show();
    }
  });
})();

// The middle action opens a native dialog. Keep the four real page links,
// their history entries, and any open composer draft intact.
(() => {
  const dock=document.querySelector('body > nav.bottom-nav:not([data-guest])');
  const csrf=document.querySelector('meta[name="csrf-token"]')?.content;
  if(!dock?.querySelector('a[href="/search"]')||!csrf||!window.HTMLDialogElement||!HTMLDialogElement.prototype.showModal||
    document.body.matches('.call-page,.direct-chat,.group-chat,.broadcast,.portrait-page')||
    !dock.querySelector('a[href^="/profile/"]'))return;
  const uk=document.documentElement.lang==='uk';
  const t=(ua,en)=>uk?ua:en;
  const svg=d=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+d+'"/></svg>';
  const trigger=document.createElement('button');
  trigger.type='button';
  trigger.className='fluid-plus';
  trigger.setAttribute('aria-label',t('Створити','Create'));
  trigger.setAttribute('aria-haspopup','dialog');
  trigger.setAttribute('aria-controls','fluid-create');
  trigger.setAttribute('aria-expanded','false');
  trigger.innerHTML=svg('M12 5v14M5 12h14');
  const sheet=document.createElement('dialog');
  sheet.id='fluid-create';
  sheet.setAttribute('aria-labelledby','fluid-title');
  sheet.innerHTML='<header><h2 id="fluid-title" tabindex="-1" autofocus>'+t('Створити','Create')+'</h2><button type="button" aria-label="'+
    t('Закрити','Close')+'">'+svg('M6 6l12 12M6 18 18 6')+'</button></header>';
  const close=()=>sheet.close();
  sheet.querySelector('button').onclick=close;
  const composer=document.querySelector('details.composer:not(.studio-compose)');
  function compose(){
    if(!composer){
      // The feed is an eligible portable-radio destination. Treat this
      // shortcut like its normal link so creating a post doesn't restart
      // the active decoder or discard the current browser history entry.
      if(window.OrysaRadio?.portable&&window.OrysaNavigation)window.OrysaNavigation.visit('/#compose');
      else location.assign('/#compose');
      return;
    }
    const modal=composer.closest('#profile-publish');
    composer.open=true;
    if(modal){
      if(!modal.open)modal.showModal();
      modal.scrollTop=0;
    }else{
      composer.scrollIntoView({block:'start',behavior:'instant'});
      composer.querySelector('textarea[name=body]')?.focus({preventScroll:true});
    }
  }
  function story(){
    let input=document.querySelector('form[action="/stories"] input[data-autosubmit-form]');
    if(!input){
      const form=document.createElement('form');
      form.method='post';form.action='/stories';form.enctype='multipart/form-data';
      form.innerHTML='<input type="hidden" name="csrf_token"><input hidden type="file" required data-autosubmit-form name="image" accept="image/png,image/jpeg,image/gif,image/webp,video/mp4,video/webm">';
      form.elements.csrf_token.value=csrf;
      document.body.append(form);
      input=form.elements.image;
      bindStoryDraft(input);
    }
    input.click();
  }
  function live(){
    const panel=document.getElementById('new-live');
    if(location.pathname==='/live' && panel && location.hash==='#new-live'){
      panel.scrollIntoView({block:'start'});
      panel.focus({preventScroll:true});
    } else location.assign('/live#new-live');
  }
  const actions=[
    ['post',t('Допис','Post'),t('Текст, фото, відео й монтаж','Text, photos, video & editing'),'M14 5H6a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-7M9 15l1-4 9-9 3 3-9 9z',compose],
    ['story',t('Історія','Story'),t('Фото чи відео на 24 години','Photo or video for 24 hours'),'M12 3a9 9 0 1 1-9 9M4 7l.2-.3M7 4l.3-.2M8 12h8m-4-4v8',story],
    ['live',t('Прямий ефір','Live'),t('Налаштувати трансляцію','Set up a broadcast'),'M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14M8 8a6 6 0 0 0 0 8m8-8a6 6 0 0 1 0 8m-2-4a2 2 0 1 1-4 0 2 2 0 1 1 4 0',live],
  ];
  const formats=document.createElement('div');
  formats.className='publish-options';
  sheet.append(formats);
  for (const [key,title,sub,path,run] of actions) {
    const item=document.createElement('button');
    item.type='button';
    item.dataset.create=key;
    item.onclick=()=>{close();run();};
    item.innerHTML='<i>'+svg(path)+'</i><span>'+title+'<small>'+sub+'</small></span>'+svg('M9 6l6 6-6 6');
    formats.append(item);
  }
  const panel=document.getElementById('profile-publish');
  const form=panel?.querySelector('.composer-form');
  const audience=form?.elements.namedItem('audience');
  const author=document.querySelector('#world-room h1');
  if (form && author && audience && !form.querySelector('.publish-author')) {
    const byline=document.createElement('div');
    byline.className='publish-author';
    const name=document.createElement('strong');
    name.textContent=author.textContent.trim();
    const avatar=form.parentElement.querySelector(':scope > .avatar-mini');
    if(avatar)byline.append(avatar);
    audience.setAttribute('aria-label',t('Хто побачить допис','Post audience'));
    const label=audience.closest('label');
    byline.append(name,audience);
    label?.remove();
    form.prepend(byline);
  }
  dock.querySelector('a[href="/search"]').after(trigger);
  document.querySelector(".feed-actions")?.closest("main")?.classList.add("quiet-feed");
  document.body.append(sheet);
  trigger.onclick=()=>{sheet.showModal();trigger.setAttribute('aria-expanded','true');};
  sheet.onclose=()=>trigger.setAttribute('aria-expanded','false');
  sheet.onclick=e=>{
    if(e.target!==sheet)return;
    const r=sheet.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();
  };
  window.addEventListener('pagehide',()=>{if(sheet.open)close();});
  if(location.hash==='#new-video')location.replace('/video-editor');
})();

// Keep the current post or video mounted. Reuse the same permissions,
// reply forms, reporting controls and submission path as the permalink.
(() => {
  const account=document.querySelector('.bottom-nav a[href^="/profile/"]');
  if(!account||!window.HTMLDialogElement||!HTMLDialogElement.prototype.showModal||
    !window.AbortController||!window.fetch)return;
  const uk=document.documentElement.lang==='uk';
  const t=(ua,en)=>uk?ua:en;
  const clips='.thread-card video[id^="video-"]';
  const pauseClips=(root,except)=>root.querySelectorAll(clips).forEach(v=>{
    if(v!==except&&!v.paused)v.pause();
  });
  document.addEventListener('play',e=>{
    if(!e.target.matches?.(clips))return;
    pauseClips(document,e.target);
    document.querySelectorAll('article.post > video,.slide video,article.post .post-media video').forEach(v=>{
      if(!v.paused && !v.closest('.thread-card'))v.pause();
    });
  },true);
  window.addEventListener('pagehide',()=>pauseClips(document));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)pauseClips(document);});
  const reveal=video=>{
    video.preload='metadata';
    video.focus({preventScroll:true});
    video.scrollIntoView({block:'center',behavior:'instant'});
  };
  if(/^#video-\d+$/.test(location.hash)){
    const video=document.querySelector('.thread-card video'+location.hash);
    if(video)reveal(video);
  }
  const drafts=new Map();
  let activeThread, returningThread;
  if(/^#comment-\d+$/.test(location.hash)){
    const reply=document.querySelector('.thread-card '+location.hash+' .reply-box');
    if(reply){reply.open=true;reply.scrollIntoView({block:'center'});}
  }
  document.addEventListener('click',async event=>{
    const link=event.target.closest('.post-actions a[href],.slide-rail a[href],article.post > .comments a[href]');
    if(!link||event.defaultPrevented||event.button||event.metaKey||event.ctrlKey||event.shiftKey||
      event.altKey||link.origin!==location.origin||link.closest('dialog')||link.matches('.watch-share'))return;
    const match=/^\/posts\/(\d+)\/comments$/.exec(link.pathname);
    const host=link.closest('article.post,.slide');
    if(!match||!host||document.querySelector('dialog[open]'))return;
    event.preventDefault();
    const count=host.querySelector('[data-comment-count]');
    const inline=host.querySelector(':scope > form.comment-form input[name=body]');
    const id=match[1];
    const panel=document.createElement('dialog');
    panel.className='fluid-thread';
    let restoreThread;
    if(host.matches('article.post[id]')){
      panel.dataset.threadPost=host.id;
      // The browser can scroll the focused link again after dialog.close().
      // A quick second tap on that post must not record the shifted position.
      const openingWidth=innerWidth;
      const previous=returningThread;
      const top=previous?.host===host && previous.width===openingWidth
        ? previous.top : host.getBoundingClientRect().top;
      previous?.release();
      const guard=new AbortController();
      let expiry;
      const release=()=>{
        if(returningThread?.panel===panel)returningThread=undefined;
        clearTimeout(expiry);
        guard.abort();
      };
      // A rotation reflows the card and invalidates the saved pixel offset,
      // even if the phone rotates back before the close event is delivered.
      window.addEventListener('resize',()=>{
        if(innerWidth!==openingWidth)release();
      },{signal:guard.signal});
      const realign=()=>{
        if(guard.signal.aborted||innerWidth!==openingWidth)return;
        if(!host.isConnected||panel.open||document.querySelector('dialog[open]'))return;
        const delta=host.getBoundingClientRect().top-top;
        if(Math.abs(delta)>.5)scrollBy({top:delta,behavior:'instant'});
      };
      panel.dataset.threadOffset=String(top);
      // A native close can move focus before queued onclose cleanup runs.
      // Anchor the card independently, including rapid close and reopen.
      restoreThread=()=>{
        if(guard.signal.aborted||activeThread && activeThread.panel!==panel)return release();
        if(returningThread?.panel===panel)return;
        returningThread={panel,host,top,width:openingWidth,release};
        expiry=setTimeout(release,1000);
        // A tap on the same link can reuse the anchor. Actual scrolling,
        // rotation or interacting elsewhere always ends restoration.
        for(const type of ['wheel','touchmove','keydown','pagehide'])
          window.addEventListener(type,release,{capture:true,passive:true,signal:guard.signal});
        window.addEventListener('pointerdown',e=>{
          if(!link.contains(e.target))release();
        },{capture:true,passive:true,signal:guard.signal});
        let frames=0;
        function restore(){
          if(guard.signal.aborted)return;
          if(!host.isConnected || document.querySelector('dialog[open]'))return release();
          realign();
          if(++frames<5)requestAnimationFrame(restore);
        }
        restore();
      };
      panel.addEventListener('close',restoreThread,{once:true});
      if(previous)realign();
    }
    panel.setAttribute('aria-labelledby','thread-title');
    panel.innerHTML='<header><button type="button" class="thread-grip" aria-label="'+
      t('Змінити висоту','Change height')+'"><i></i></button><h2 id="thread-title">'+
      t('Коментарі','Comments')+' <small></small></h2><button type="button" class="thread-exit" aria-label="'+
      t('Закрити','Close')+'">×</button></header><p role="status">'+t('Завантажуємо…','Loading…')+'</p>';
    const number=panel.querySelector('small');
    number.textContent=count?.textContent||'';
    const grip=panel.querySelector('.thread-grip');
    const stop=new AbortController();
    // Mobile browsers can move and shrink the visual viewport without
    // changing dvh. Keep the input and the grip in its visible portion.
    const viewport=window.visualViewport;
    if(viewport){
      const fit=()=>{
        if(viewport.scale>1)return;
        const inset=Math.max(0,innerHeight-viewport.height-viewport.offsetTop);
        panel.style.setProperty('--thread-keyboard',Math.ceil(inset)+'px');
        panel.style.setProperty('--thread-room',Math.floor(viewport.height)+'px');
        panel.classList.toggle('thread-tight',viewport.height<310);
      };
      fit();
      viewport.addEventListener('resize',fit,{signal:stop.signal});
      viewport.addEventListener('scroll',fit,{signal:stop.signal,passive:true});
    }
    const sizes=[35,65,96];
    let size=1,start=null,card;
    const resize=index=>{
      size=index;
      document.body.style.setProperty('--thread-height',sizes[size]+'dvh');
      grip.setAttribute('aria-label',t('Змінити висоту','Change height')+' · '+sizes[size]+'%');
    };
    resize(1);
    // Closing returns focus synchronously. Do not leave geometry or
    // scroll restoration to a queued onclose, which may follow a new tap.
    const close=()=>{
      panel.close();
      restoreThread?.();
    };
    panel.querySelector('.thread-exit').onclick=close;
    grip.onpointerdown=e=>{
      if(e.isPrimary&&e.button===0){start=e.clientY;grip.setPointerCapture(e.pointerId);}
    };
    grip.onpointercancel=()=>{start=null;};
    grip.onpointerup=e=>{
      if(start===null)return;
      const dy=e.clientY-start;start=null;
      if(Math.abs(dy)<16)return;
      if(size===0&&dy>48)close();
      else resize(Math.min(2,Math.max(0,size+(dy>0?-1:1))));
      grip.dataset.dragged='1';
    };
    grip.onclick=e=>{
      if(!e.detail||!grip.dataset.dragged)resize((size+1)%3);
      delete grip.dataset.dragged;
    };
    grip.onkeydown=e=>{
      if(!['ArrowDown','ArrowUp'].includes(e.key))return;
      e.preventDefault();resize(Math.max(0,Math.min(2,size+(e.key==='ArrowUp'?1:-1))));
    };
    panel.onclick=e=>{if(e.target===panel&&e.clientY<panel.getBoundingClientRect().top)close();};
    const save=()=>{
      for(const form of panel.querySelectorAll('form.comment-form')){
        const key=id+':'+(form.elements.parent_id?.value||'');
        const body=form.elements.body.value;
        if(body)drafts.set(key,body);else drafts.delete(key);
        if(!form.elements.parent_id&&inline)inline.value=body;
      }
    };
    const hide=()=>{if(panel.open)close();};
    panel.onclose=()=>{
      pauseClips(panel);
      stop.abort();save();
      window.removeEventListener('pagehide',hide);
      // Native close events are queued: a newer sheet can already be open.
      if(activeThread?.panel===panel){
        document.body.style.removeProperty('--thread-height');
        activeThread=undefined;
      }
      if(activeThread?.host!==host) host.classList.remove('thread-host');
      panel.remove();
    };
    window.addEventListener('pagehide',hide);
    document.body.append(panel);
    if(activeThread && activeThread.host!==host) activeThread.host.classList.remove('thread-host');
    activeThread={panel,host};
    host.classList.add('thread-host');
    panel.showModal();
    try{
      const res=await fetch(link.pathname,{signal:stop.signal,cache:'no-store',redirect:'error'});
      if(!res.ok)throw Error();
      const view=new DOMParser().parseFromString(await res.text(),'text/html');
      if(!panel.open)return;
      card=view.querySelector('main > .thread-card');
      if(!card||card.dataset.thread!==id||
        view.querySelector('.bottom-nav a[href^="/profile/"]')?.getAttribute('href')!==account.getAttribute('href'))throw Error();
      for(const form of card.querySelectorAll('form.comment-form')){
        const parent=form.elements.parent_id?.value;
        form.elements.body.enterKeyHint='send';
        form.elements.body.value=(!parent&&inline)?inline.value:drafts.get(id+':'+(parent||''))||'';
        if(parent&&form.elements.body.value)form.closest('details').open=true;
      }
      card.addEventListener('thread-sent',e=>{
        const {count:total,submitted,parent}=e.detail;
        if(Number.isInteger(total)){
          number.textContent=total;
          if(count)count.textContent=total;
        }
        if(panel.open)return save();
        const key=id+':'+(parent||'');
        if(drafts.get(key)===submitted)drafts.delete(key);
        if(!parent&&inline?.value===submitted)inline.value='';
      });
      panel.querySelector('[role=status]').replaceWith(card);
      const list=card.querySelector('.comments');
      const target=/^#comment-\d+$/.test(link.hash) && card.querySelector(link.hash);
      const reply=target && target.querySelector('details.reply-box');
      const video=/^#video-\d+$/.test(link.hash)&&card.querySelector('video'+link.hash);
      if(video){
        resize(2);
        reveal(video);
      }else if(reply){
        reply.open=true;
        resize(2);
        reply.querySelector('input[name=body]')?.focus({preventScroll:true});
        target.scrollIntoView({block:'center',behavior:'instant'});
      }else list.scrollTop=list.scrollHeight;
      card.addEventListener('focusin',e=>{
        if(e.target.matches('input,textarea')&&size<2)resize(2);
      });
    }catch{
      if(!panel.open)return;
      const fallback=document.createElement('a');
      fallback.textContent=t('Відкрити коментарі на сторінці допису','Open comments on the post page');
      fallback.href=link.pathname+link.hash;
      panel.querySelector('[role=status]').replaceChildren(fallback);
    }
  });
})();

// Resume an explicit dock return or a post's own history entry. Direct links
// keep their native scroll behavior. Store no content, file names or search text.
(() => {
  const dock = document.querySelector('body > nav.bottom-nav:not([data-guest])');
  const owner = dock?.querySelector('a[href^="/profile/"]')?.getAttribute('href');
  const home = dock?.querySelector('a[href="/"]');
  if (!owner || !home) return;
  const key = 'orysa:reading';
  const read = () => {
    try {
      const entry = JSON.parse(sessionStorage.getItem(key));
      if (entry?.owner === owner && Date.now() - entry.time < 1800000 &&
          ['all','foryou','following','news'].includes(entry.mode) &&
          Number.isSafeInteger(entry.page) && entry.page >= 1) return entry;
    } catch {}
  };
  const write = entry => {
    try {
      if (entry) sessionStorage.setItem(key, JSON.stringify(entry));
      else sessionStorage.removeItem(key);
    } catch {}
  };
  const plain = e => !e.defaultPrevented && !e.button && !e.metaKey && !e.altKey && !e.ctrlKey && !e.shiftKey;
  const tabs = document.querySelector('main > .feed-tabs.home-filters');
  if (location.pathname !== '/') {
    function resume(e) {
      if (!plain(e)) return;
      const entry = read();
      if (!entry) return;
      const url = new URL('/', location.origin);
      if (entry.mode !== 'all' || entry.page > 1) url.searchParams.set('feed', entry.mode);
      if (entry.mode === 'news' && ['video','full','channels'].includes(entry.topic)) url.searchParams.set('topic',entry.topic);
      if (entry.page > 1) url.searchParams.set('page', entry.page);
      write({...entry, pending:url.pathname + url.search, requested:Date.now()});
      if (url.search) {
        e.preventDefault();
        if (window.OrysaNavigation && window.OrysaRadio?.portable) window.OrysaNavigation.visit(url.href);
        else location.assign(url.href);
      }
    }
    home.addEventListener('click', resume);
    document.querySelector('main > .thread-card + p > a[href="/"]')?.addEventListener('click', resume);
    return;
  }
  if (!tabs) return;
  const selected = tabs.querySelector('a[aria-current]');
  if (!selected) return;
  const mode = new URL(selected.href).searchParams.get('feed');
  const entry = read();
  write(null);
  if (!location.hash && entry?.pending === location.pathname + location.search &&
      entry.mode === mode && Date.now() - entry.requested < 15000 &&
      Number.isFinite(entry.offset)) alignReturn(entry);

  function alignReturn(entry) {
    const post = mode === 'news'
      ? [...document.querySelectorAll('#news-feed article:not([hidden]) .news-story')].find(link => link.href === entry.story)?.closest('.news-card')
      : /^post-\d+$/.test(entry.post) && document.getElementById(entry.post);
    if (post && post.matches('article.post, #news-feed .news-card')) {
      // Also preserve the position of a profile tapped near the bottom.
      const dockTop = dock.getBoundingClientRect().top;
      const bottom = dockTop > innerHeight / 2 ? dockTop : innerHeight;
      const offset = Math.min(bottom - 48, Math.max(64 - post.offsetHeight, entry.offset));
      // Use layout coordinates, independent of the card entrance animation.
      // The first layout is provisional: fonts, deferred cards and the native
      // history scroll can settle after it. Coalesce corrections into frames,
      // and relinquish control immediately on any new reader gesture.
      const stop = new AbortController();
      const options = {capture:true, passive:true, signal:stop.signal};
      let frame = 0;
      let observer;
      const align = () => {
        frame = 0;
        if (stop.signal.aborted || !post.isConnected) return;
        const delta = offsetInView(post) - offset;
        if (Math.abs(delta) > 1) scrollBy({top:delta, behavior:'instant'});
      };
      const schedule = () => {
        if (!frame && !stop.signal.aborted) frame = requestAnimationFrame(align);
      };
      const release = () => {
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        observer?.disconnect();
        stop.abort();
      };
      for (const type of ['pointerdown','wheel','touchstart','keydown','pagehide']) {
        window.addEventListener(type, release, options);
      }
      for (const type of ['resize','scroll','pageshow','load']) {
        window.addEventListener(type, schedule, options);
      }
      if (window.ResizeObserver) {
        observer = new ResizeObserver(schedule);
        observer.observe(tabs.parentElement);
        observer.observe(post);
      }
      document.fonts?.ready.then(schedule, () => {});
      align();
      schedule();
      setTimeout(release, 2000);
    }
  }
  home.addEventListener('click', e => {
    if (!plain(e) || !scrollY || location.hash || home.href === location.href) return;
    e.preventDefault();
    const still = window.orysaFluidStill?.() ?? matchMedia('(prefers-reduced-motion: reduce)').matches;
    scrollTo({top:0, behavior:still ? 'instant' : 'smooth'});
  });
  let clickedReturn;
  // A cold Back loads just one server page, not all the pages appended
  // above this card. Remember this card's position instead of a document Y.
  if (mode !== 'news') {
    // A second gesture supersedes a navigation that may have been cancelled.
    const clearIntent = () => { clickedReturn = undefined; };
    window.addEventListener('pointerdown', clearIntent, {capture:true, passive:true});
    window.addEventListener('keydown', clearIntent, {capture:true});
    document.addEventListener('click', e => {
      const link = e.target.closest('a[href]');
      if (!plain(e) || !link || link.target || link.origin !== location.origin || location.hash ||
          !/^\/(?:profile\/[a-zA-Z0-9_]+|posts\/\d+\/comments)$/.test(link.pathname)) return;
      // An ordinary comments tap opens a sheet and stays on this page.
      if (link.pathname.endsWith('/comments') && !link.closest('.fluid-thread') &&
          window.HTMLDialogElement?.prototype.showModal && window.AbortController && window.fetch) return;
      // The open sheet is tied to the post that opened it, independently
      // of thread-host (a visual class that a delayed close can still affect).
      const sheet = link.closest('.fluid-thread[open]');
      const sheetPost = sheet?.dataset.threadPost;
      const post = link.closest('article.post') || (sheetPost ? document.getElementById(sheetPost) : null);
      if (!post?.matches('article.post[id]')) return;
      const url = new URL(location.href);
      if (url.searchParams.has('before')) return;
      const page = Number(post.dataset.feedPage) || 1;
      if (page > 1) url.searchParams.set('page',page);
      else url.searchParams.delete('page');
      const sheetOffset = Number(sheet?.dataset.threadOffset);
      const offset = sheetPost === post.id && Number.isFinite(sheetOffset) ? sheetOffset : offsetInView(post);
      const feedReturn = {owner, mode, post:post.id, offset, time:Date.now()};
      // A return via the dock should resume the same intentionally opened
      // card as browser Back, rather than an earlier, partly visible post.
      clickedReturn = {...feedReturn, page};
      try { history.replaceState({...history.state, feedReturn}, '', url.href); } catch {}
    }, true);
    window.addEventListener('pageshow', event => {
      clearIntent();
      const {feedReturn, ...rest} = history.state || {};
      if (!feedReturn || feedReturn.owner !== owner || feedReturn.mode !== mode || location.hash) return;
      try { history.replaceState(rest, ''); } catch {}
      if (event.persisted || Date.now() - feedReturn.time > 1800000 ||
          !Number.isFinite(feedReturn.offset)) return;
      if (!event.isTrusted || performance.getEntriesByType('navigation')[0]?.type === 'back_forward') {
        requestAnimationFrame(() => alignReturn(feedReturn));
      }
    });
  }
  window.addEventListener('pagehide', () => {
    if (clickedReturn && Date.now() - clickedReturn.time < 5000) {
      write(clickedReturn);
      return;
    }
    const selector = mode === 'news' ? '#news-feed article:not([hidden]) .news-card' : 'main article.post[id]';
    const post = scrollY > 96 && Array.from(document.querySelectorAll(selector))
      .find(node => {
        const r = node.getBoundingClientRect();
        return r.bottom > 90 && r.top < innerHeight - 60;
      });
    const page = Number(post?.dataset?.feedPage || new URLSearchParams(location.search).get('page')) || 1;
    if (!post && mode === 'all' && page === 1) return write(null);
    const story = mode === 'news' && post ? post.querySelector('a')?.href : undefined;
    const topic = mode === 'news' && new URLSearchParams(location.search).get('topic');
    write({owner, mode, topic, page, time:Date.now(), post:post?.id, story, offset:post ? offsetInView(post) : 0});
  });
})();

(() => {
  const tabs = document.querySelector("main > nav.home-filters");
  if (!tabs) return;
  const header = document.querySelector("header.topbar");
  // Measure distance from the turning point, not per-event deltas. A
  // short reversal or iOS overscroll should not flash the filters back.
  const narrow = matchMedia("(max-width:760px)");
  const position = () => Math.max(0, Math.min(scrollY, document.documentElement.scrollHeight - innerHeight));
  let anchor = position(), hidden = false;
  const align = () => {
    const bottom = header?.getBoundingClientRect().bottom || 0;
    tabs.style.setProperty("--feed-edge", Math.max(0, bottom) + "px");
  };
  function setHidden(next, y) {
    hidden = next;
    anchor = y;
    tabs.classList.toggle("feed-away", hidden);
    tabs.classList.toggle("feed-return", !hidden && y > 0);
    if (!hidden) align();
  }
  const reset = () => setHidden(false, position());
  function scrollFilters() {
    if (!narrow.matches || !tabs.isConnected) return;
    const y = position();
    if (hidden) {
      anchor = Math.max(anchor, y);
      if (y <= 8 || anchor - y >= 40) setHidden(false, y);
    } else {
      anchor = Math.min(anchor, y);
      if (y === 0) tabs.classList.remove("feed-return");
      if (y - anchor >= 48 && !tabs.matches(":has(:focus-visible)")) setHidden(true, y);
    }
  }
  align();
  window.addEventListener("scroll", scrollFilters, {passive:true});
  window.addEventListener("resize", align);
  narrow.addEventListener("change", reset);
  tabs.addEventListener("focusin", reset);
  window.addEventListener("orysa:depart", () => {
    window.removeEventListener("scroll", scrollFilters);
    window.removeEventListener("resize", align);
    narrow.removeEventListener("change", reset);
  }, {once:true});
  tabs.addEventListener("click", event => {
    if (!event.target.closest("a[aria-current=page]") || scrollY < 100 ||
        event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const still = window.orysaFluidStill?.() ?? matchMedia("(prefers-reduced-motion:reduce)").matches;
    window.scrollTo({top:0,behavior:still?"instant":"smooth"});
  });
})();

(() => {
  if (location.pathname !== "/video-editor") return;
  function prepareStudio(){
    const form=document.querySelector(".studio-compose .composer-form:not(.video-reply-form)");
    const launch=form?.querySelector(".studio-launch");
    const source=form?.querySelector(".composer-media");
    if(!launch || !source || launch.contains(source))return;
    const uk=document.documentElement.lang==="uk";
    const note=launch.querySelector("small");
    if(note){
      note.hidden=true;
      const status=new MutationObserver(()=>{note.hidden=false;status.disconnect()});
      status.observe(note,{childList:true,characterData:true,subtree:true});
    }
    const filters=launch.querySelector(".cut-open");
    if(filters)filters.textContent=uk?"Фільтри й розмір":"Filters and size";
    const full=launch.querySelector(".studio-start");
    if(full)full.textContent=uk?"Монтаж OpenCut":"Edit in OpenCut";
    form.prepend(source);
    source.after(launch);
    form.closest(".studio-compose").classList.add("studio-ready");
    const caption=form.querySelector("textarea[name=body]");
    if(caption)caption.placeholder=uk?"Додайте підпис…":"Add a caption…";
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",prepareStudio,{once:true});
  else prepareStudio();
})();

// Preserve a usable submit button without JS or while editing a draft.
(() => {
  const region = document.querySelector('.rt-filter select[name=region]');
  if (!region || !region.form.requestSubmit) return;
  const form = region.form;
  const draft = document.querySelector('.rt-compose textarea');
  const initial = region.value;
  const apply = form.querySelector('button');
  const sync = () => { apply.hidden = !draft?.value.trim(); };
  draft?.addEventListener('input', sync);
  sync();
  region.addEventListener('change', () => {
    if (draft?.value.trim()) {
      if (!confirm(document.documentElement.lang === 'uk' ? 'Змінити регіон і втратити текст теми?' : 'Change region and discard the draft?')) {
        region.value = initial;
        return;
      }
    }
    form.requestSubmit();
  });
})();
