// Featured story. The regular feed, composer and pagination stay in the same document.
(() => {
  const data = document.querySelector('meta[name="orysa-world"]');
  if (!data) return;
  const t = (ua,en) => document.documentElement.lang==='uk' ? ua : en;
  const user = document.querySelector('.bottom-nav a[href^="/profile/"]');
  const choices = JSON.parse(data.content);
  const key = 'orysa:sofia:'+(user?.pathname || 'guest')+':';
  function read(name,fallback) {
    try { return JSON.parse(localStorage.getItem(key+name)) ?? fallback; }
    catch { return fallback; }
  }
  async function save(item,value) {
    if (user) {
      const res = await postJson('/world/choice',{item,value});
      if (!res.ok) throw Error();
    } else localStorage.setItem(key+item,JSON.stringify(value));
    choices[item] = value;
  }
  if (!user) for (const item of ['like','bookmark','coat']) choices[item] = read(item,null);
  const valid = n=>Number.isInteger(n) && n>=0 && n<4;
  let coat = valid(choices.coat) ? choices.coat : 2;
  const svg=worldIcon;
  const sofia=t('Софія Коваль','Sofia Koval');
  const feed=t('Стрічка','Feed'), room=t('Світ Софії','Sofia’s world'), wardrobe=t('Гардероб','Wardrobe');
  const studio=t('3D-студія','3D Studio'), runway=t('Подіум','Runway');
  const coatParam=new URLSearchParams(location.search).get('coat');
  if (/^[0-3]$/.test(coatParam)) coat=Number(coatParam);
  const wardrobeLabel=t('Гардероб колекції','Collection wardrobe');
  const names=[t('Шкіряна косуха','Biker jacket'),t('Графітовий бомбер','Graphite bomber'),t('Лавандова куртка','Lilac jacket'),t('Молочний тренч','Ivory trench')];
  const action=(id,label,icon,css='')=>`<button type="button" class="${css}" data-do="${id}" title="${label}" aria-label="${label}">${svg(icon)}</button>`;
  const head=`<div class="ow-head"><button data-do="home"><img src="/static/orbit.svg" alt="">Orysa</button>${action('menu',t('Меню','Menu'),'more','ow-more')}</div>`;
  const dock=which=>`<nav class="ow-glass ow-dock" aria-label="${[feed,room,wardrobeLabel][which]}">
    <button data-do="home" ${which===2?'':'aria-current="page"'}>${svg('home')}${feed}</button>
    <a href="/search">${svg('search')}${t('Пошук','Search')}</a>
    <a href="/messages">${svg('chat')}${t('Чати','Chats')}</a>
    <a href="${user?.pathname||'/login'}" >${svg('profile')}${t('Профіль','Profile')}</a></nav>`;
  const pin=(id,label)=>`<button data-do="${id}" class="ow-pin ow-${id==='style'?'tag':id}"><i></i><span>${label}</span></button>`;
  const lightNames=[t('Світанок','Dawn'),t('Захід сонця','Sunset'),t('Сутінки','Dusk')];
  const back=label=>`<button data-do="back" class="ow-back" aria-label="${label}">${svg('next')}</button>`;
  const pauseText=t('Зупинити рух','Pause motion'),playText=t('Увімкнути рух','Resume motion');
  const root=document.createElement('section');
  root.id='orysa-world';
  root.dir='ltr';
  root.setAttribute('aria-label','Orysa · '+sofia);
  root.innerHTML=`
  <div class="ow-reel">
    <section class="ow-pane ow-feed" aria-label="${feed}">
      <div class="ow-summit"><img class="ow-scene" fetchpriority="high" draggable="false" src="/static/sofia-feed.webp" alt="${t('Софія в Карпатах на заході сонця','Sofia at sunset in the mountains')}"></div>
      <div class="ow-flare"></div><canvas class="ow-snow" aria-hidden="true"></canvas>
      ${head}
      <div class="ow-tabs ow-glass">
        <button aria-pressed="true" data-do="for-you">${t('Для вас','For you')}</button>
        <a href="/?feed=following">${t('Підписки','Following')}</a>
      </div>
      <div class="ow-reactions">
        ${action('like',t('Подобається','Like'),'like')}
        ${action('note',t('Мої нотатки','My notes'),'chat')}
        ${action('share',t('Поділитися','Share'),'share')}
        ${action('bookmark',t('Зберегти історію','Bookmark story'),'bookmark')}
      </div>
      <button class="ow-author" data-do="room"><span></span>${sofia}</button>
      <button class="ow-story" data-do="room"><b>${t('Світ автора','Creator’s world')}</b><i>${svg('arrow')}</i></button>
      ${dock(0)}
    </section>
    <section class="ow-pane ow-room" aria-label="${room}">
      <img class="ow-scene" draggable="false" src="/static/sofia-loft.webp" alt="">
      <div class="ow-flare"></div><div class="ow-glint"></div>
      <div class="ow-floor"><b></b><i></i></div>
      <div class="ow-actor" tabindex="0" role="slider" aria-label="${t('Обертати Софію','Turn Sofia')}" aria-valuemin="0" aria-valuemax="359" aria-valuenow="0">
        <img src="/static/runway-7.webp" draggable="false" alt="${sofia}">
      </div>
      ${head}${back(feed)}<h2>${room}</h2>
      ${pin('style',wardrobe)}
      ${pin('light',t('Світло','Light'))}
      ${pin('walk',t('Хода','Walk'))}
      ${pin('shop',runway)}
      ${dock(1)}
    </section>
    <section class="ow-pane ow-style" aria-label="${wardrobeLabel}">
      <div class="ow-portraits"><img class="ow-scene" draggable="false" alt="${names[coat]}" src="/static/sofia-${coat}.webp"></div>
      <div class="ow-flare"></div>
      ${head}${back(room)}
      <button class="piece-pin" data-do="inspect" aria-pressed="false"><span></span></button>
      <div class="ow-tray ow-glass">
        <div><h2>${wardrobe}</h2><a class="ow-open-piece">${t('У магазин','Shop')} ${svg('next')}</a><button data-do="save"></button></div>
        <div class="ow-coats">${names.map((name,i)=>`<button title="${name}" aria-label="${name}" data-coat="${i}"><span></span></button>`).join('')}</div>
      </div>
      ${dock(2)}
    </section>
  </div>
  <div class="ow-notice ow-glass" role="status"></div>
  <dialog class="ow-dialog ow-glass">
    ${action('close',t('Закрити','Close'),'close')}
    <div class="ow-menu">
      <h2>Orysa</h2>
      <button data-do="room">${room} ${svg('next')}</button>
      <button data-do="style">${wardrobeLabel} ${svg('next')}</button>
      <a href="${user ? user.pathname+'#studio' : '/model?look=15'}">${studio} ${svg('arrow')}</a>
      <a class="ow-try-on" href="/me?tab=wardrobe">${t('До гардероба','Open wardrobe')} ${svg('arrow')}</a>
      <a href="/shop/runway">${runway} SS27 ${svg('arrow')}</a>
      <a href="/?feed=all">${t('Усі дописи','All posts')} ${svg('arrow')}</a>
      <a href="${user?'/settings':'/login'}">${user?t('Налаштування','Settings'):t('Увійти','Sign in')} ${svg('next')}</a>
      <button data-do="motion"></button>
    </div>
    <form class="ow-note" method="dialog">
      <h2>${t('Мої нотатки','My notes')}</h2>
      <p>${t('Видно лише вам у цьому браузері.','Only visible to you in this browser.')}</p>
      <textarea maxlength="1200" rows="5" aria-label="${t('Нотатка до історії','Story note')}"></textarea>
      <button type="submit">${t('Зберегти','Save')}</button>
    </form>
    <div class="ow-link"><h2>${t('Посилання','Story link')}</h2><input aria-label="URL" readonly></div>
  </dialog>`;
  document.querySelector('header.topbar').before(root);
  const $=s=>root.querySelector(s), $$=s=>[...root.querySelectorAll(s)];
  const panes=$$('.ow-pane'), actor=$('.ow-actor'), dlg=$('dialog');
  if (data.dataset.show) {
    const link=document.createElement('a');
    link.href=data.dataset.show;
    link.textContent=t('Фільм колекції SS27','SS27 collection film');
    $('.ow-menu [data-do="motion"]').before(link);
  }
  // Preserve the local poster on slow connections or if autoplay is blocked.
  let film;
  function syncFilm() {
    const url=data.dataset.feed;
    if (!url || navigator.connection?.saveData || !moving() || !shown(0)) {
      film?.pause();
      return;
    }
    if (!film) {
      film=document.createElement('video');
      film.className='ow-scene';
      film.setAttribute('aria-hidden','true');
      film.muted=film.loop=film.playsInline=true;
      film.addEventListener('playing',()=>{
        if(!moving() || !shown(0)){film.pause();return;}
        panes[0].classList.add('ow-filming');
        weather();
      });
      film.addEventListener('error',()=>{
        panes[0].classList.remove('ow-filming');
        delete data.dataset.feed;
        film.remove();
        weather();
      });
      film.src=url;
      $('.ow-summit').append(film);
    }
    if(film.paused) film.play().catch(()=>panes[0].classList.remove('ow-filming'));
  }
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  const wide=matchMedia('(min-width:900px) and (min-height:481px) and (min-aspect-ratio: 21/20)');
  let paused=reduced.matches, walking=false, lighting=1, angle=0;
  let index=0, viewer, loading=false, timer, onscreen=true;
  const routes=['home','room','style'];
  const shown=n=>wide.matches || n===index;
  let away=false;
  const moving=()=>!paused && !away && onscreen && !document.hidden && !dlg.open;
  let badgeTimer, saving=false;
  function illuminate(pin) {
    clearTimeout(badgeTimer);
    $('.ow-pin.lit')?.classList.remove('lit');
    if(!pin)return;
    pin.classList.add('lit');
    badgeTimer=setTimeout(()=>pin.classList.remove('lit'),1900);
  }
  function notice(msg,n=index) {
    if(!shown(n) || away)return;
    const text=$('.ow-notice');
    text.textContent=msg;
    text.style.left=wide.matches ? (n+.5)*100/3+'%' : '50%';
    text.classList.add('ow-show');
    clearTimeout(timer);
    timer=setTimeout(()=>text.classList.remove('ow-show'),2100);
  }
  function roomState() {
    const walk=$('.ow-walk'), light=$('.ow-light');
    const stepping=walking && !paused;
    walk.setAttribute('aria-pressed',String(stepping));
    walk.querySelector('span').textContent=stepping?t('Поза','Pose'):t('Хода','Walk');
    walk.setAttribute('aria-label',stepping?t('Зупинити ходу','Stop walking'):t('Увімкнути ходу','Start walking'));
    root.classList.toggle('ow-stride',stepping && !!viewer);
    panes[1].dataset.light=String(lighting);
    light.setAttribute('aria-label',t('Змінити світло','Change lighting')+' · '+lightNames[lighting]);
    light.querySelector('span').textContent=lightNames[lighting];
  }
  async function loadActor() {
    if (loading || viewer || !shown(1) || away || !onscreen || document.hidden) return;
    loading=true;
    actor.setAttribute('aria-busy','true');
    let instance;
    try {
      const mod=await import(versioned('/static/runway-3d.js'));
      if(away || !shown(1))return;
      instance=mod.viewer(assetV,{preview:true});
      instance.suspend(true);
      await instance.select(actor,6);
      if(away){instance.dispose();return;}
      instance.portrait({model:7,tone:coat+1});
      instance.light(lighting);
      instance.turn(angle);
      if (walking) instance.pose('walk');
      viewer=instance;
      displayedCoat=coat;
    } catch {
      instance?.dispose();
      actor.classList.remove('live');
      walking=false;
      notice(t('3D недоступне. Торкніться моделі для повтору','3D unavailable. Tap the model to retry'),1);
    } finally {
      loading=false;
      actor.removeAttribute('aria-busy');
      sync();
    }
  }
  function sync() {
    const run=moving();
    root.classList.toggle('ow-static',!run);
    viewer?.suspend(!run || !shown(1));
    if(!run || !shown(1)){
      cancelAnimationFrame(coast);
      viewer?.gaze(0);
    }
    $('[data-do="motion"]').textContent=paused?playText:pauseText;
    roomState();syncFilm();weather();blink();
  }
  function inspect(zoom) {
    panes[2].classList.toggle('zoom-piece',zoom);
    $('.piece-pin').setAttribute('aria-pressed',String(zoom));
  }
  function show(n, push=true) {
    const previous=index;
    clearTimeout(timer);
    illuminate(null);
    $('.ow-notice').classList.remove('ow-show');
    index=Math.min(2,Math.max(0,n));
    if(!shown(2))inspect(false);
    panes.forEach((pane,i)=>{
      pane.inert=!wide.matches && i!==index;
      pane.dataset.place=String(Math.sign(i-index));
    });
    if (push && routes[index]!==location.hash.slice(1)) {
      history.pushState(history.state,'','#'+routes[index]);
    }
    if (push && moving() && wide.matches) {
      const target=index===1?actor:index===2?$('.ow-tray'):$('.ow-story');
      target.animate([{scale:1},{scale:1.045,offset:.36},{scale:1}],{duration:720,easing:'ease-out'});
    }
    if (!wide.matches && previous!==index && panes[previous].contains(document.activeElement))
      [$('.ow-story'),$('.ow-tag'),$('.piece-pin')][index].focus({preventScroll:true});
    sync();
    loadActor();
  }
  function fromHash() {
    const number=routes.indexOf(location.hash.slice(1));
    show(number,false);
    if(number===2) {
      const value=new URL(location.href).searchParams.get('coat');
      if(/^[0-3]$/.test(value))fit(Number(value));
    }
  }
  window.addEventListener('hashchange',fromHash);
  wide.addEventListener('change',()=>show(index,false));
  reduced.addEventListener('change',()=>{paused=reduced.matches;sync();});
  function update() {
    const shop=$('.ow-open-piece');
    const pin=$('.piece-pin');
    pin.querySelector('span').textContent=names[coat];
    pin.setAttribute('aria-label',t('Деталі · ','Details · ')+names[coat]);
    shop.href='/shop?piece='+studioCoats[coat][0];
    $('.ow-try-on').href='/me?tab=wardrobe&piece='+studioCoats[coat][0];
    shop.setAttribute('aria-label',names[coat]+t(' у магазині',' in shop'));
    // Updating social buttons must not restart the actor's rig.
    if (viewer && displayedCoat!==coat) {
      viewer.portrait({model:7,tone:coat+1});
      displayedCoat=coat;
    }
    for (const item of ['like','bookmark']) $('[data-do="'+item+'"]').setAttribute('aria-pressed',String(choices[item]===1));
    $$('.ow-coats button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===coat)));
    $('[data-do="save"]').textContent=choices.coat===coat?t('Збережено','Saved'):t('Зберегти','Save');
    $('[data-do="save"]').disabled=saving || requested!==coat || choices.coat===coat;
    $('.ow-coats').setAttribute('aria-busy',String(requested!==coat));
  }
  let requested=coat, displayedCoat, selection=0;
  async function fit(n) {
    if(!valid(n))return;
    const turn=++selection;
    requested=n;
    update();
    if(n===coat)return;
    const photo=new Image();
    photo.className='ow-scene';
    photo.draggable=false;
    photo.alt=names[n];
    photo.src='/static/sofia-'+n+'.webp';
    try { await photo.decode(); }
    catch {
      if(turn===selection){
        requested=coat; update();
        notice(t('Спробуйте ще раз','Try again'),2);
      }
      return;
    }
    if (turn!==selection || n===coat) return;
    revealCoat($('.ow-portraits'),photo,n<coat,!moving() || !shown(2));
    $('.ow-portraits').append($('.ow-portraits .ow-eyes'));
    coat=n;
    if(location.hash==='#style' || coatParam!==null){
      const next=new URL(location.href);
      next.searchParams.set('coat',String(n));
      history.replaceState(history.state,'',next);
    }
    update();

  }
  function openDialog(view,n) {
    for (const name of ['menu','note','link']) $('.ow-'+name).hidden=name!==view;
    dlg.style.setProperty('--panel',wide.matches?(n+.5)*100/3+'%':'50%');
    dlg.showModal();
    sync();
  }
  dlg.addEventListener('close',sync);
  dlg.addEventListener('click',e=>{
    if (e.target!==dlg) return;
    const r=dlg.getBoundingClientRect();
    if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) dlg.close();
  });
  $('.ow-note').onsubmit=e=>{
    e.preventDefault();
    try { localStorage.setItem(key+'note',$('textarea').value.trim());dlg.close();notice(t('Нотатку збережено','Note saved'),0); }
    catch { notice(t('Не вдалося зберегти','Unable to save'),0); }
  };
  async function share() {
    const url=location.origin+'/?world=sofia';
    try {
      if(navigator.share) return await navigator.share({title:'Orysa · '+sofia,url});
      await navigator.clipboard.writeText(url);
      notice(t('Посилання скопійовано','Link copied'),0);
    } catch(e) {
      if(e.name==='AbortError') return;
      $('.ow-link input').value=url;
      openDialog('link',0);
      $('.ow-link input').select();
    }
  }
  async function persist(button,item) {
    if(button.disabled)return;
    if(item==='coat')saving=true;
    button.disabled=true;
    const value=item==='coat'?coat:1-(choices[item]||0);
    try {
      await save(item,value);
      if (item==='coat') notice(user?t('Вибране фото колекції збережено','Collection photo saved'):t('Вибране фото збережено на пристрої','Collection photo saved locally'),2);
      if (item==='bookmark') notice(value?t('Історію збережено','Story saved'):t('Прибрано зі збережених','Bookmark removed'),0);
    } catch { notice(t('Не вдалося зберегти','Unable to save'),item==='coat'?2:0); }
    finally { if(item==='coat')saving=false; button.disabled=false; update(); }
  }
  function toggleWalk() {
    walking=paused || !walking;
    if(walking)paused=false;
    viewer?.pose(walking?'walk':'idle');
    illuminate($('.ow-walk'));
    sync();
    loadActor();
  }
  root.addEventListener('click',e=>{
    const btn=e.target.closest('button');
    if (!btn || (!btn.dataset.do && !btn.hasAttribute('data-coat'))) return;
    if (btn.hasAttribute('data-coat')) return fit(+btn.dataset.coat);
    const action=btn.dataset.do;
    const n=panes.indexOf(btn.closest('.ow-pane'));
    if (dlg.open) dlg.close();
    switch(action) {
      case 'back': return show(n-1);
      case 'home':
        if (user && (n===0 || btn.closest('.ow-dock'))) return location.assign('/');
        if (n===0 && btn.closest('.ow-dock')) return document.querySelector('header.topbar').scrollIntoView({behavior:paused?'instant':'smooth'});
        return show(0);
      case 'for-you': location.assign('/?feed=foryou');return;
      case 'room': return show(1);
      case 'style': return show(2);
      case 'menu': return openDialog('menu',n);
      case 'like': case 'bookmark': return persist(btn,action);
      case 'inspect':
        return inspect(!panes[2].classList.contains('zoom-piece'));
      case 'save': return persist(btn,'coat');
      case 'note': $('textarea').value=read('note','');openDialog('note',0);$('textarea').focus();return;
      case 'share': return share();
      case 'shop': location.assign('/shop/runway');return;
      case 'motion': paused=!paused;sync();if(!paused) viewer?.pose(walking?'walk':'idle');return;
      case 'walk': return toggleWalk();
      case 'light':
        lighting=(lighting+1)%3;
        roomState();
        illuminate(btn);
        return viewer?.light(lighting);
    }
  });
  $('.ow-feed').addEventListener('dblclick',e=>{
    if(e.target.closest('a,button') || choices.like===1) return;
    $('[data-do="like"]').click();
  });
  function turn(next) {
    angle=next;
    viewer?.turn(next);
    actor.setAttribute('aria-valuenow',String((Math.round(angle*180/Math.PI)%360+360)%360));
  }
  let drag, coast=0;
  function release(velocity) {
    // Exponential damping integrates to a finite angle even at low frame rates.
    if (!moving() || Math.abs(velocity)<.15) return;
    let last=performance.now();
    function step(now) {
      if (!moving() || !shown(1)) return;
      const elapsed=Math.min(.09,Math.max(0,(now-last)/1000));
      last=now;
      const k=Math.exp(-5.6*elapsed);
      turn(angle+velocity*(1-k)/5.6);
      velocity*=k;
      if (Math.abs(velocity)>.035) coast=requestAnimationFrame(step);
    }
    coast=requestAnimationFrame(step);
  }
  root.addEventListener('pointerdown',e=>{
    if (!e.isPrimary || e.button || e.target.closest('dialog,a,button')) return;
    const spin=actor.contains(e.target), pane=e.target.closest('.ow-pane');
    if (!pane) return;
    cancelAnimationFrame(coast);
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,angle,spin,pane,speed:0,time:e.timeStamp};
    pane.setPointerCapture(e.pointerId);
  });
  root.addEventListener('pointermove',e=>{
    if(viewer && moving() && shown(1)) {
      const box=panes[1].getBoundingClientRect();
      if(e.clientX>=box.left && e.clientX<=box.right) viewer.gaze((e.clientX-box.left)/box.width*2-1);
    }
    if (drag?.id!==e.pointerId) return;
    const dx=e.clientX-drag.x;
    if (drag.spin) {
      const next=drag.angle+dx*.017;
      const speed=(next-angle)*1000/Math.max(10,e.timeStamp-drag.time);
      drag.speed=.54*drag.speed+.46*Math.max(-6,Math.min(6,speed));
      drag.time=e.timeStamp;
      turn(next);
    }
  });
  panes[1].addEventListener('pointerleave',()=>viewer?.gaze(0));
  root.addEventListener('pointercancel',()=>drag=null);
  root.addEventListener('pointerup',e=>{
    if (drag?.id!==e.pointerId) return;
    const {x,y,spin,pane,speed,time}=drag;
    drag=null;
    const dx=e.clientX-x, dy=e.clientY-y;
    if(spin) {
      if (Math.hypot(dx,dy)<7) toggleWalk();
      else if (e.timeStamp-time<100) release(speed);
    } else if (Math.abs(dx)>Math.max(38,Math.abs(dy))) {
      if (pane===panes[2]) fit((requested+(dx<0?1:3))%4);
      else if (!wide.matches) show(index+(dx<0?1:-1));
    }
  });
  root.addEventListener('keydown',e=>{
    if(dlg.open || e.ctrlKey || e.metaKey || e.altKey) return;
    if(e.key==='Escape' && panes[2].classList.contains('zoom-piece'))return inspect(false);
    if(e.key==='Escape' && index) return show(index-1);
    if (e.target===actor) cancelAnimationFrame(coast);
    if (e.target===actor && e.key==='Home') { e.preventDefault();turn(0);return; }
    if (e.target===actor && ['Enter',' '].includes(e.key)) {e.preventDefault();return toggleWalk();}
    if(!['ArrowLeft','ArrowRight'].includes(e.key)) return;
    e.preventDefault();
    const step=e.key==='ArrowLeft'?-1:1;
    if(e.target===actor) turn(angle+step*Math.PI/12);
    else if(e.target.hasAttribute('data-coat')) {
      const n=(Number(e.target.dataset.coat)+4+step)%4;
      $$('.ow-coats button')[n].focus();
      fit(n);
    } else show(index+step);
  });
  // Snowfall in three depth bands. A gust changes the trajectory of each flake
  // according to its drag and depth. Stop drawing when the story leaves view.
  const snow=$('.ow-snow'), ctx=snow.getContext('2d');
  const flakes=Array.from({length:78},(_,i)=>({
    x:Math.random(),y:Math.random(),z:[.34,.65,1.2][i%3],a:Math.random()*6.28
  }));
  let raf=0,last=0,wind=0;
  function weather() {
    const run=ctx && moving() && shown(0) && !panes[0].classList.contains('ow-filming');
    if(run && !raf) raf=requestAnimationFrame(frame);
    if(!run) { cancelAnimationFrame(raf);raf=last=0; }
  }
  function frame(now) {
    raf=requestAnimationFrame(frame);
    if (now-last<33) return;
    const dt=Math.min(.08,(now-last)/1000);
    last=now;
    const w=snow.clientWidth, h=snow.clientHeight;
    if (snow.width!==w*2 || snow.height!==h*2) { snow.width=w*2; snow.height=h*2;ctx.scale(2,2); }
    ctx.clearRect(0,0,w,h);
    wind+=(Math.sin(now*.0006)*.026+.014-wind)*dt;
    for (const f of flakes) {
      f.x=(f.x+(wind+Math.sin(f.a+now*.0015)*.019)*f.z*dt+1)%1;
      f.y=(f.y+(.035+.048*f.z)*dt)%1;
      ctx.fillStyle='rgba(255,246,234,'+(.26+.27*f.z+.14*Math.cos(f.a+now*.002))+')';
      ctx.beginPath();
      ctx.arc(f.x*w,f.y*h,f.z*1.45,0,Math.PI*2);
      ctx.fill();
    }
  }
  // Eyelid paths use the same image coordinates as the two editorial frames.
  // The upper lid rotates down over the cornea before the lower lid rises.
  function eyelids(parent, outdoors) {
    const ns='http://www.w3.org/2000/svg';
    const layer=document.createElementNS(ns,'svg');
    const id=outdoors?'snow-lid':'studio-lid';
    layer.setAttribute('aria-hidden','true');
    layer.setAttribute('viewBox',outdoors?'0 0 887 1774':'0 0 1024 1536');
    layer.classList.add('ow-eyes');
    const eyes=outdoors ? [[407,491,-17,1.03],[516,459,-14,.76]] : [[574,229,-10,1],[651,216,-7,.78]];
    layer.innerHTML=`<defs><radialGradient id="${id}" cy="20%" r="86%">
      <stop stop-color="${outdoors?'#bc7155':'#c07962'}"/><stop offset=".65" stop-color="${outdoors?'#99533f':'#a15a4b'}"/>
      <stop offset="1" stop-color="#592b24"/></radialGradient></defs>`+
      eyes.map(([x,y,a,s])=>`<g transform="translate(${x} ${y}) rotate(${a}) scale(${s} 1)">
       <path fill="url(#${id})"/>
       <path fill="none" stroke="#371a1a" stroke-width="4" stroke-linecap="round"/>
      </g>`).join('');
    parent.append(layer);
    const parts=layer.querySelectorAll('g');
    let opened=true;
    return progress=>{
      if (!progress && opened) return;
      opened=!progress;
      layer.style.opacity=Math.min(1,progress*2);
      if (opened) return;
      const k=Math.sin(progress*Math.PI/2);
      const arc=`M-29 2 Q0 ${-19+35*k} 29 2`;
      for(const g of parts) {
        g.firstElementChild.setAttribute('d',arc+' Q-2 -33 -29 2');
        g.lastElementChild.setAttribute('d',arc);
      }
    };
  }
  const eyes=[eyelids($('.ow-summit'),true),null,eyelids($('.ow-portraits'),false)];
  let blinkTimer=0,blinkFrame=0,cycle=0;
  function blink() {
    clearTimeout(blinkTimer);
    cancelAnimationFrame(blinkFrame);
    eyes[0](0);eyes[2](0);
    if(!moving() || (index===1 && !wide.matches)) return;
    const n=wide.matches ? (cycle%2 ? 0:2) : index;
    blinkTimer=setTimeout(()=>{
      const start=performance.now();
      function tick(now) {
        const t=Math.max(0,now-start);
        eyes[n](t<78?t/78:Math.max(0,1-((t-78)/127)));
        if (t<205) blinkFrame=requestAnimationFrame(tick);
        else {cycle++;blink();}
      }
      blinkFrame=requestAnimationFrame(tick);
    },[2270,1850,2390,1970,1530,2630][cycle%6]*(wide.matches?1:1.82));
  }

  const resume=()=>{ sync(); loadActor(); };
  document.addEventListener('visibilitychange',resume);
  window.addEventListener('pagehide',e=>{
    away=true; drag=null; clearTimeout(timer); illuminate(null); sync();
    if(!e.persisted){ viewer?.dispose(); viewer=null; }
  });
  window.addEventListener('pageshow',e=>{ if(e.persisted){away=false;resume();} });
  new IntersectionObserver(entries=>{
    onscreen=entries[entries.length-1].isIntersecting;
    resume();
  }).observe(root);
  const chrome=()=>document.body.classList.toggle('ow-full',root.getBoundingClientRect().bottom>innerHeight*.42);
  addEventListener('scroll',chrome,{passive:true});
  addEventListener('resize',chrome);
  chrome();update();fromHash();
})();
