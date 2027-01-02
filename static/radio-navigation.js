// Route eligible links in the current document while a listener has a player.
// Each view is fresh authenticated HTML. No page content goes in the history,
// a client cache or local storage. The stream stays attached to the same body.
(() => {
  "use strict";
  const build=new URL(document.currentScript.src).searchParams.get("v");
  if(!build||!window.AbortController||!window.PageTransitionEvent||!window.fetch)return;
  const meta=(doc,name)=>doc.head.querySelector('meta[name="'+name+'"]')?.content;
  const account=doc=>doc.querySelector('.bottom-nav a[href^="/profile/"]')?.getAttribute("href");
  const owner=account(document), token=meta(document,"csrf-token");
  if(!owner||!token)return;
  const eligible=url=>url.origin===location.origin&&!url.username&&!url.password&&
    /^\/(?:messages(?:\/[a-zA-Z0-9_]{3,30})?|profile\/[a-zA-Z0-9_]{3,30}|me|people|search|notifications|shop|marketplace|saved|connections|trending|groups(?:\/[a-z0-9][a-z0-9-]{2,39})?|posts\/[0-9]+|settings)?$/.test(url.pathname)&&
    !url.searchParams.has("hidden")&&url.searchParams.get("world")!=="sofia";
  const busy=()=>!!document.querySelector('.incoming-call,.note-studio[open],.call-panel[open],[data-recording],.chats-obscured,meta[name="orysa-chat-until"]');
  const canVisit=url=>eligible(url)&&!busy()&&window.OrysaRadio?.portable;
  const time=window.setTimeout.bind(window), cancel=window.clearTimeout.bind(window);
  let previous=document.referrer, current=new URL(location.href), pending=null, swapping=false;
  let sequence=0, index=0, scope=new AbortController();
  const positions=new Map(), timers=new Set(), frames=new Set();
  const stable=new Set(["radio-navigation","radio-player","radio-library","together-music"]);
  const files=new Set(["app","phone-video","clear-nav","world-profile","world-closet","model-studio",
    "clear-feed","watch-friends","feed-video","feed-feedback","feed-views","clear-search","clear-chat","clear-shop","connections","clear-settings","passkeys",
    "together-video","video-notes","duel-chat","chat-gallery","chat-table","chat-four","chat-together",
    "sports-core","chat-arena","chat-tower","chat-pool","chat-rally","chat-penalty","chat-live","chat-puzzle","chat-play","chat-practice",
    "chat-sky","chat-catapult","chat-resolve","chat-stickers","chat-boards","chat-cards","chat-fleet","chat-adventures","chat-moments",
    "chat-moments.world","chat-moments.games","living-dialogue9",
    "story-studio","chat-portraits","orysa-ui","fluid-motion","sound-identity","filters","radio","radio-room",...stable]);

  function validate(doc){
    if(account(doc)!==owner||meta(doc,"csrf-token")!==token||
       meta(doc,"orysa-stations")!==meta(document,"orysa-stations")||
       meta(doc,"orysa-version")!==meta(document,"orysa-version")||
       doc.documentElement.lang!==document.documentElement.lang||
       !doc.querySelector("body > main#main")||doc.querySelector("base,meta[http-equiv],iframe,object,embed"))return null;
    // DOMParser treats the fallback inside noscript as markup even though
    // this document has scripting enabled. Never activate fallback styles.
    doc.querySelectorAll("noscript").forEach(node=>node.remove());
    const scripts=[];
    for(const node of doc.body.querySelectorAll("script")){
      const match=/^\/static\/([a-z0-9-]+|chat-moments\.(?:world|games))\.js\?v=([a-f0-9]+)$/.exec(node.getAttribute("src")||"");
      if(!match||!files.has(match[1])||match[2]!==build||!node.defer||scripts.includes(match[1]))return null;
      scripts.push(match[1]);
      node.remove();
    }
    if(!scripts.includes("radio-navigation")||!scripts.includes("app")||scripts.at(-1)!=="radio-room")return null;
    return scripts.filter(name=>!stable.has(name));
  }
  // Preload only assets declared by the authenticated view, without evaluating
  // scripts or applying styles to the outgoing screen.
  function prepare(doc,names,hints){
    const jobs=[];
    for(const name of names){
      const src="/static/"+name+".js?v="+build;
      if(document.querySelector('script[src="'+src+'"]'))continue;
      const hint=document.createElement("link");
      hint.rel="preload";hint.as="script";hint.href=src;
      hints.push(hint);document.head.append(hint);
    }
    for(const link of doc.head.querySelectorAll('link[rel="stylesheet"]')){
      const href=link.getAttribute("href");
      if(!/^\/static\/[a-z0-9-]+\.css\?v=[a-f0-9]+$/.test(href)||!href.endsWith("?v="+build))throw Error("view style");
      if(document.head.querySelector('link[rel="stylesheet"][href="'+href+'"]'))continue;
      const hint=document.createElement("link");
      hint.href=href;hint.rel="stylesheet";hint.media="not all";
      jobs.push(new Promise((resolve,reject)=>{hint.onload=resolve;hint.onerror=reject;}));
      hints.push(hint);document.head.append(hint);
    }
    return Promise.all(jobs);
  }
  function attributes(node,source){
    for(const name of node.getAttributeNames())node.removeAttribute(name);
    for(const name of source.getAttributeNames())node.setAttribute(name,source.getAttribute(name));
  }
  function mount(doc,names){
    const sheets=new Map(Array.from(document.head.querySelectorAll('link[rel="stylesheet"]'),s=>[s.href,s]));
    for(const next of doc.head.querySelectorAll('link[rel="stylesheet"]')){
      const sheet=sheets.get(next.href);
      sheet.removeAttribute("media");
      sheet.onload=sheet.onerror=null;
      document.head.append(sheet);
      sheets.delete(next.href);
    }
    for(const node of sheets.values())node.remove();
    document.title=doc.title;
    // Keep the installed app's viewport and status bar stable during audio navigation.
    const pageMeta='meta:not([charset],[name="viewport"],[name="apple-mobile-web-app-capable"],[name="apple-mobile-web-app-status-bar-style"],[name="mobile-web-app-capable"],[data-radio-tint])';
    document.head.querySelectorAll(pageMeta).forEach(el=>el.remove());
    document.head.append(...doc.head.querySelectorAll(pageMeta));
    attributes(document.documentElement,doc.documentElement);
    attributes(document.body,doc.body);
    for(const node of [...document.body.childNodes]){
      if(!node.matches?.("audio.radio-audio,.radio-sky"))node.remove();
    }
    document.body.append(...doc.body.childNodes);
    window.scrollTo({top:0,behavior:"instant"});
    // Dynamically inserted scripts with async=false run in document order.
    return Promise.all(names.map(name=>new Promise((resolve,reject)=>{
      const script=document.createElement("script");
      script.async=false;
      script.src="/static/"+name+".js?v="+build;
      script.onload=resolve;script.onerror=reject;
      document.body.append(script);
    })));
  }
  function leave(){
    window.dispatchEvent(new Event("orysa:depart"));
    window.dispatchEvent(new PageTransitionEvent("pagehide",{persisted:false}));
    scope.abort();
    for(const id of timers)cancel(id);
    for(const id of frames)cancelAnimationFrame(id);
    frames.clear();timers.clear();
    scope=new AbortController();
  }
  let queued;
  async function visit(href,back=false){
    const url=new URL(href,location.href);
    if(swapping){
      if(back){queued=null;location.reload();}
      else queued=url.href;
      return;
    }
    pending?.abort();
    if(!eligible(url)||busy()||!back&&!canVisit(url)){
      if(back)location.reload();else location.assign(url.href);
      return;
    }
    const job=pending=new AbortController(), hints=[];
    const timeout=time(()=>job.abort(),6500);
    const before=back?current.href:location.href;
    try{
      if(url.pathname==="/me"){
        const resolved=await fetch(url,{signal:job.signal,credentials:"same-origin",cache:"no-store",
          mode:"same-origin",redirect:"error",headers:{Accept:"application/json","X-Orysa-Resolve":"profile"}});
        const path=resolved.ok&&(await resolved.json()).profile;
        const target=path&&new URL(path,location.origin);
        if(!target||target.pathname!==owner||!eligible(target))throw Error("profile changed");
        url.href=target.href;
      }
      const response=await fetch(url,{signal:job.signal,cache:"no-store",credentials:"same-origin",
        redirect:"error",mode:"same-origin",headers:{Accept:"text/html"}});
      if(!response.ok||response.headers.get("X-Orysa-View")!==build||
          !response.headers.get("Content-Type")?.startsWith("text/html"))throw Error("view unavailable");
      const doc=new DOMParser().parseFromString(await response.text(),"text/html");
      const names=validate(doc);
      if(!names)throw Error("incompatible view");
      if(job!==pending||job.signal.aborted)throw Error("canceled");
      await Promise.race([prepare(doc,names,hints),new Promise((_,reject)=>{
        job.signal.addEventListener("abort",()=>reject(Error("canceled")),{once:true});
      })]);
      if(job!==pending)return;
      if(!back&&(document.hidden||busy()||location.href!==before))return;
      if(job.signal.aborted||account(document)!==owner)throw Error("view changed");
      cancel(timeout);
      swapping=true;
      positions.set(index,scrollY);
      if(!back){
        history.scrollRestoration="manual";
        history.replaceState({...history.state,orysaView:index},"");
      }
      leave();
      if(!back)history.pushState({orysaView:++sequence},"",url.href);
      previous=before;current=url;index=history.state?.orysaView??++sequence;
      const mounted=mount(doc,names);
      const guard=time(()=>location.reload(),6500);
      try{await mounted;}finally{cancel(guard);}
      window.dispatchEvent(new PageTransitionEvent("pageshow",{persisted:false}));
      if(back&&positions.has(index))window.scrollTo({top:positions.get(index),behavior:"instant"});
      else if(url.hash)document.getElementById(url.hash.slice(1))?.scrollIntoView();
      if(document.activeElement===document.body){
        // A create shortcut has a specific destination, not merely a new
        // page. Match the native #compose entry's focus instead of putting
        // keyboard and assistive-technology users on the main container.
        if(url.hash==="#compose")
          document.querySelector('details.composer[open] textarea[name=body]')?.focus({preventScroll:true});
        if(document.activeElement===document.body)document.getElementById("main")?.focus({preventScroll:true});
      }
    }catch{
      if(job!==pending)return;
      queued=null;
      if(back||swapping&&location.href===url.href)location.reload();
      else location.assign(url.href);
    }finally{
      cancel(timeout);
      for(const hint of hints)if(hint.rel==="preload"||hint.media)hint.remove();
      if(job===pending){
        pending=null;swapping=false;
        const next=queued;queued=null;
        if(next && next!==location.href && !document.hidden && !busy()) visit(next);
      }
    }
  }
  // A ring can arrive after the old handlers are gone and before the
  // next page has adopted the stream. Silence it during that gap as well.
  function interruptTransfer(event){
    const transfer=window.OrysaPlayback;
    if(!transfer)return;
    transfer.interrupted=true;
    if(event.type==="orysa:chat-locked")transfer.locked=true;
    transfer.audio?.pause();
    transfer.engine?.pause();
  }
  for(const type of ["orysa:ring","recordstart","orysa:apple-player","orysa:chat-locked"])
    document.addEventListener(type,interruptTransfer,true);

  // Register the router itself outside the per-view listener lifetime.
  document.addEventListener("click",e=>{
    if(e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    const link=e.target.closest?.("a[href]");
    if(!link||link.target||link.hasAttribute("download")||link.relList.contains("external"))return;
    const url=new URL(link.href,location.href);
    if(!canVisit(url)||url.pathname===location.pathname&&url.search===location.search)return;
    e.preventDefault();
    visit(url);
  });
  window.addEventListener("popstate",e=>{
    const id=e.state?.orysaView;
    if(!sequence||id===index||id==null&&current.pathname===location.pathname)return;
    e.stopImmediatePropagation();
    visit(location.href,true);
  },true);
  window.addEventListener("pagehide",e=>{
    if(e.isTrusted){const job=pending;pending=null;queued=null;job?.abort();}
  });
  window.addEventListener("pageshow",e=>{
    if(e.persisted && swapping && !pending)location.reload();
  });
  window.OrysaNavigation=Object.freeze({
    visit:href=>visit(href),get referrer(){return previous;},
    retainInterval:id=>timers.delete(id)
  });

  // The classic page scripts bind to a few long-lived targets. Give those
  // registrations one lifetime without modifying EventTarget.prototype or
  // touching listeners on elements, audio, sockets or abort signals.
  for(const target of [window,document,document.body,document.documentElement,window.visualViewport]){
    if(!target)continue;
    const on=target.addEventListener.bind(target);
    target.addEventListener=(type,fn,options)=>{
      const opts=typeof options==="boolean"?{capture:options}:{...options};
      if(!opts.signal)opts.signal=scope.signal;
      else if(AbortSignal.any)opts.signal=AbortSignal.any([opts.signal,scope.signal]);
      else scope.signal.addEventListener("abort",()=>target.removeEventListener(type,fn,opts),{once:true});
      on(type,fn,opts);
    };
  }
  for(const kind of ["Timeout","Interval","AnimationFrame"]){
    const frame=kind==="AnimationFrame", pool=frame?frames:timers;
    const start=frame?"requestAnimationFrame":"set"+kind, stop=frame?"cancelAnimationFrame":"clear"+kind;
    const schedule=window[start].bind(window), clear=window[stop].bind(window);
    window[start]=(callback,...args)=>{
      if(typeof callback!=="function")return schedule(callback,...args);
      const id=schedule(function(...values){
        if(kind!=="Interval")pool.delete(id);
        return callback.apply(this,values);
      },...args);
      pool.add(id);return id;
    };
    window[stop]=id=>{pool.delete(id);clear(id);};
  }
})();
