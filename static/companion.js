// Miso is a free room companion. Only the server updates care and daily rewards.
export function install(root,hero,t,paint) {
  let data=JSON.parse(root.dataset.collection).daily, busy=false;
  function node(tag,cls,parent,text='') {
    const el=document.createElement(tag);
    el.className=cls;
    if(tag==='button')el.type='button';
    if(text)el.textContent=text;
    parent.append(el);
    return el;
  }
  const launch=node('button','miso-open',hero);
  launch.innerHTML='<svg viewBox="0 0 24 24" width="21" height="21" fill="currentColor" aria-hidden="true"><ellipse cx="8.5" cy="5.5" rx="2.4" ry="3.4"/><ellipse cx="15.5" cy="5.5" rx="2.4" ry="3.4"/><ellipse cx="3.5" cy="11" rx="2.2" ry="3"/><ellipse cx="20.5" cy="11" rx="2.2" ry="3"/><path d="M5 18Q5 15 10 11Q12 9 14 11Q19 15 19 18Q19 22 15 21Q12 20 9 21Q5 22 5 18"/></svg>';
  node('span','',launch,t('Місо','Miso'));
  launch.setAttribute('aria-haspopup','dialog');
  const roomPiece=node('div','miso-placed',hero);
  roomPiece.setAttribute('aria-hidden','true');
  const vessel=node('canvas','',roomPiece);
  const dlg=node('dialog','miso',document.body);
  dlg.setAttribute('aria-label',t('Місо й декор','Miso and decor'));
  dlg.style.setProperty('--pet-landscapes','url("'+versioned('/static/miso-journey.webp')+'")');
  const head=node('header','',dlg);
  const balance=node('strong','',head);
  const clothes=node('button','pet-open',head,t('Гардероб','Wardrobe'));
  clothes.setAttribute('aria-label',t('Гардероб Місо','Miso’s wardrobe'));
  const close=node('button','miso-x',head,'×');
  close.setAttribute('aria-label',t('Закрити','Close'));
  close.onclick=()=>dlg.close();
  const tabs=node('div','miso-tabs',dlg);
  const panes=[t('Місо','Miso'),t('Колесо','Wheel'),t('Декор','Decor'),t('Призи','Prizes')].map((label,i)=>{
    const tab=node('button','',tabs,label);
    const panel=node('section','miso-pane',dlg);
    tab.onclick=()=>{if(!busy)select(i);};
    return {tab,panel};
  });
  const [home,spin,shop,prizes]=panes.map(p=>p.panel);
  const panel=node('section','pet-dress',dlg);
  panel.hidden=true;
  const msg=node('p','miso-msg',dlg);
  msg.setAttribute('role','status');
  const note=node('small','miso-note',dlg);
  const field=node('div','miso-field',home);
  const scene=node('div','miso-scenery',field);
  scene.setAttribute('aria-hidden','true');
  const room=node('button','miso-floor',hero);
  room.setAttribute('aria-label',t('Відкрити Місо','Open Miso'));
  room.setAttribute('aria-haspopup','dialog');
  room.onclick=()=>launch.click();
  const portrait=node('button','miso-cat',field);
  portrait.disabled=true;
  portrait.setAttribute('aria-label',t('Місо. Стрілки обертають модель','Miso. Arrow keys rotate the model'));
  const nap=node('button','miso-nap',field);
  nap.onclick=()=>claim(data.pet.rest?'wake':'sleep');
  const zoom=node('button','miso-zoom',field);
  function inspect(on){
    zoom.setAttribute('aria-pressed',String(on));
    zoom.textContent=on?t('Віддалити','Zoom out'):t('Ближче','Zoom in');
    model?.inspect(on);
  }
  zoom.onclick=()=>inspect(zoom.getAttribute('aria-pressed')!=='true');
  const tip=node('small','miso-tip',home,t('Мейн-кун','Maine Coon'));
  let model,restTimer;
  inspect(false);
  const stats=node('div','miso-stats',home);
  const needs=['food','energy','mood'].map((key,i)=>{
    const label=node('label','',stats,[t('Ситість','Food'),t('Енергія','Energy'),t('Настрій','Mood')][i]);
    const count=node('b','',label);
    const bar=node('progress','',label);
    bar.max=100;
    return pet=>{
      bar.value=pet[key];
      count.textContent=pet[key];
    };
  });
  const bond=node('div','miso-bond',home);
  const affection=node('span','',bond);
  const meter=node('progress','',bond);
  meter.setAttribute('aria-label',t('Дружба з Місо','Friendship with Miso'));
  const invite=node('button','miso-invite',home,t('Покликати Місо','Call Miso'));
  const reply=node('div','miso-reply',hero);
  reply.setAttribute('role','status');
  invite.hidden=true;
  invite.onclick=()=>{
    if(busy||!model||!ball.hidden)return;
    dlg.close();
    model.call(data.days);
  };
  const petId='miso';
  const closet=()=>data.wardrobes[petId];
  const wardrobeName=t('Гардероб Місо','Miso’s wardrobe');
  let wardrobe,opening=false;
  const outfitColors={moon:2,lantern:9,aurora:3,amber:1,silver:2,chestnut:4,opal:5,lagoon:6,ember:7,nebula:8};
  function outfit(id=closet().equipped){
    const color=outfitColors[id]??0;
    model?.coat(color,id);
    field.dataset.coat=String(color);
    if(id!=='natural'){
      const look=closet().items.find(i=>i.id===id);
      clothes.title=t(look.ua,look.en);
    }else clothes.title=wardrobeName;
  }
  outfit();

  import(versioned('/static/miso-3d.js')).then(({mountMiso})=>{
    model=mountMiso({room,portrait,dialog:dlg,home,hero,nap,tip,reply,url:versioned,t});
    outfit();
    model.setSleep(!!data.pet.rest);
    invite.hidden=room.hidden||!!hero.querySelector('.pm-set:not([hidden],[data-frame="0"])');
  }).catch(()=>{
    room.hidden=invite.hidden=true;
    const photo=node('img','',portrait);
    photo.alt=t('Мейн-кун','Maine Coon');
    photo.src=versioned('/static/miso.webp');
  });
  const mood=node('h2','',home);
  mood.setAttribute('aria-live','polite');
  const care=node('div','miso-care',home);
  // Like personal bests, these memories belong to one pet and account on
  // this device. Never touch a shared key if the account ID is unavailable.
  const account=root.dataset.scan;
  const memoryKey='orysa:pet:v1:'+encodeURIComponent(petId)+':'+account+':';
  const memories={};
  function recall(name){
    if(account)try{return localStorage.getItem(memoryKey+name)??memories[name];}catch{}
    return memories[name];
  }
  function remember(name,value){
    memories[name]=value;
    if(account)try{localStorage.setItem(memoryKey+name,value);}catch{}
  }
  let momentTimer,ordinaryMood;
  function firstGold(){
    if(recall('gold')||[...adventures.values()].some(({badge})=>badge.dataset.medal==='3'))return false;
    remember('gold','pending');
    return true;
  }
  function clearMoment(){
    if(!mood.dataset.moment)return;
    clearTimeout(momentTimer);
    delete mood.dataset.moment;
    mood.textContent=ordinaryMood;
    for(const star of field.querySelectorAll('.miso-spark'))star.remove();
  }
  function welcome(visit){
    if(!dlg.open||document.hidden||home.hidden||!panel.hidden||data.pet.rest||
       endGame||opening||loading||!ball.hidden)return;
    // Compare server days only after refreshing the pet. Changing the
    // device clock or returning to care after a round cannot trigger it.
    const previous=visit&&recall('day');
    const reunion=previous&&previous<data.day;
    if(visit&&(!previous||reunion))remember('day',data.day);
    const gold=recall('gold')==='pending';
    if(gold)remember('gold','seen');
    if(!gold&&!reunion)return;
    clearMoment();
    ordinaryMood=mood.textContent;
    mood.dataset.moment=gold?'gold':'reunion';
    mood.textContent=gold?t('Місо святкує перше золото!','Miso celebrates your first gold!'):
      t('Місо радий тебе бачити!','Miso is happy to see you!');
    momentTimer=setTimeout(clearMoment,3900);
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    model?.express(mood.dataset.moment);
    if(gold&&field.animate){
      for(const [left,delay,drift] of [[17,0,-14],[65,170,14],[45,395,9],[79,620,10]]){
        const star=node('span','miso-love miso-spark',field,'✦');
        star.setAttribute('aria-hidden','true');
        star.style.left=left+'%';
        star.style.color='#ffefaf';
        star.animate([{opacity:0,transform:'translateY(16px) scale(.25)'},
          {opacity:1,offset:.32,transform:'translateY(-4px) scale(.85) rotate(22deg)'},
          {opacity:0,transform:'translate('+drift+'px,-42px) scale(.3) rotate(80deg)'}],
          {delay,duration:1380,easing:'ease-out',fill:'both'}).finished.then(()=>star.remove(),()=>star.remove());
      }
    }
  }
  // Cosmetic feedback belongs to the portrait only. It never writes a care
  // action or a reward, and moving the portrait to the fitting room stops it.
  portrait.addEventListener('click',()=>{
    if(home.hidden||portrait.parentNode!==field||data.pet.rest||busy||home.classList.contains('tossing'))return;
    if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
    const heart=node('span','miso-love',field,'♥');
    heart.setAttribute('aria-hidden','true');
    heart.animate([{opacity:0,transform:'translateY(8px) scale(.4)'},{opacity:1,offset:.23},
      {opacity:0,transform:'translateY(-46px) scale(1.17) rotate(12deg)'}],
      {duration:1150,easing:'ease-out'}).finished.then(()=>heart.remove(),()=>heart.remove());
  });
  const feed=node('button','miso-feed',care);
  const play=node('button','miso-play',care);
  feed.onclick=()=>claim(data.fed?'snack':'feed');
  const journey=node('div','pet-journey',home);
  const track=node('details','pet-rank',journey);
  const title=node('summary','',track);
  const levelTag=node('strong','',title);
  const experience=node('progress','',title);
  experience.max=100;
  experience.setAttribute('aria-label',t('Досвід персонажа','Character XP'));
  const count=node('span','',title);
  const preview=node('small','',title);
  const info=node('p','',track);
  const perks=node('ul','',track);
  const lights=node('div','pet-lights',track);
  lights.setAttribute('aria-label',t('Сяйво персонажа в кімнаті','Character glow in the room'));
  lights.setAttribute('role','group');
  const personal=node('section','pet-bests',track);
  const goalCard=node('button','pet-goal',journey);
  goalCard.onclick=()=>openWardrobe(closet().goal);
  function renderGoal(){
    const item=closet().items.find(i=>i.id===closet().goal&&!i.owned);
    goalCard.hidden=!item;
    goalCard.replaceChildren();
    if(!item)return;
    const laps=Math.max(0,(item.routes||0)-data.journey.routes);
    const coins=Math.max(0,item.price-data.balance);
    node('b','',goalCard,t('Моя ціль · ','My goal · ')+t(item.ua,item.en));
    const missing=[];
    if(coins)missing.push(coins+' OC');
    if(laps){
      const noun={one:'коло',few:'кола',many:'кіл'}[new Intl.PluralRules('uk').select(laps)]||'кіл';
      missing.push(laps+' '+t(noun,laps===1?'lap':'laps'));
    }
    node('small','',goalCard,missing.length?t('Ще ','Need ')+missing.join(' · '):t('Можна придбати','Ready to buy'));
    const tracks=node('div','',goalCard);
    function meter(label,value,total){
      const progress=node('progress','',tracks);
      progress.setAttribute('aria-label',label);
      progress.max=total;
      progress.value=Math.min(value,total);
    }
    meter('OC',data.balance,item.price);
    if(item.routes)meter(t('Кола','Laps'),data.journey.routes,item.routes);
  }
  const label=node('div','pet-route',journey);
  const games=node('div','pet-games',journey);
  const challenge=node('a','pet-challenge',journey);
  challenge.href='/messages#ricochet';
  const desc=node('span','',challenge);
  node('strong','',desc,t('Викликати друга','Challenge a friend'));
  node('small','',desc,t('Перлинний рикошет · 1 на 1','Pearl Ricochet · 1 vs 1'));
  node('span','',challenge,'›').setAttribute('aria-hidden','true');
  const colors=['#45ffef','#ffa7d7','#ffca56','#9684ff','#adff65','#52acff','#ff7355','#fff4b7',
    '#72fdab','#ff6bea','#a6dfff','#ffc398','#da9dff','#ffec4c','#69e3ff','#fc7798'];
  const glowKey='orysa:glow:v1:'+root.dataset.scan;
  let selected=null;
  try{const saved=localStorage.getItem(glowKey);if(saved!==null)selected=Number(saved);}catch{}
  function showGlow(unlocked){
    const active=Number.isInteger(selected)&&selected>=0&&selected<=unlocked?selected:unlocked;
    root.toggleAttribute('data-journey-glow',!!active);
    if(active)root.style.setProperty('--pet-glow',colors[active-1]);
    lights.replaceChildren();
    if(!unlocked)return;
    for(let i=0;i<=unlocked;i++){
      const button=node('button','',lights,i?'':'×');
      button.setAttribute('aria-label',i?t('Сяйво · рівень ','Glow · level ')+i*2:t('Без сяйва','No glow'));
      button.setAttribute('aria-pressed',String(i===active));
      if(i)button.style.setProperty('--color',colors[i-1]);
      button.onclick=()=>{
        selected=i;
        try{localStorage.setItem(glowKey,String(i));}catch{}
        showGlow(unlocked);
        lights.children[i].focus({preventScroll:true});
      };
    }
  }
  const rewards=[
    [2,t('Сяйво під ногами персонажа','Character glow')],
    [3,t('Щит на старті експреса','Start the express with a shield')],
    [5,t('Магніт на 7 с у «Світлячках»','7 s magnet in Fireflies')],
    [7,t('Ширша мушля у «Рикошеті»','Wider catcher in Ricochet')],
    [9,t('Стрибок крізь кільце дає щит в експресі','Jump through a ring for an Express shield')],
    [11,t('Цвітіння у «Світлячках» триває 10 с','Fireflies bloom lasts 10 seconds')],
    [13,t('Другий поштовх у «Рикошеті» після вдалого улову','An extra nudge after a shell catch in Ricochet')]
  ];
  const levelName=t('Рівень ','Level ');
  const newColor=t('Новий колір сяйва','New glow color');
  const perk=n=>rewards.find(([level])=>level===n)?.[1]||(!(n%2)&&n<=colors.length*2?newColor:'');
  const lap=step=>step<3?t('Маршрут дня','Daily route'):t('Золоте коло','Gold lap');
  const free=t('Вільна гра','Free play');
  function objective(game,goal){
    if(game==='express')return t('Збери '+goal+' рибок','Collect '+goal+' fish');
    if(game==='meadow')return t('Злови '+goal+' світлячків','Catch '+goal+' fireflies');
    return t('Збери '+goal+' перлин','Free '+goal+' pearls');
  }
  // Medals measure personal bests on this device. The server alone grants
  // equipment, wallet balance and experience. Never award them for a best.
  function achievement(game){
    const thresholds={express:[100,350,800],meadow:[120,450,1200],bay:[400,1300,3000]}[game];
    const titles=[t('Бронза','Bronze'),t('Срібло','Silver'),t('Золото','Gold')];
    return score=>{
      const n=thresholds.filter(v=>score>=v).length;
      return {n,title:titles[n-1]||'',next:n<3?titles[n]+' · '+thresholds[n]:t('Усі медалі','All medals')};
    };
  }
  function renderBests(){
    personal.replaceChildren();
    node('strong','',personal,t('Медалі на цьому пристрої','Medals on this device'));
    for(const {name,game,badge,medals} of adventures.values()){
      let score=0;
      try{
        const id=game==='bay'?'ricochet':game;
        const legacy=account&&game==='meadow'?localStorage.getItem('orysa:meadow:v1:'+account):null;
        if(account)score=Number(localStorage.getItem('orysa:game:v1:'+id+':'+encodeURIComponent(petId)+':'+account)??legacy)||0;
      }catch{}
      const rank=medals(score);
      badge.dataset.medal=rank.n;
      badge.textContent=rank.n?'★':'';
      badge.setAttribute('aria-label',rank.title);
      const row=node('div','',personal);
      node('b','',row,name+' · '+score);
      node('span','',row,rank.next);
    }
  }
  function renderRoute(resting){
    const {level,xp,step,stages,routes}=data.journey;
    renderBests();
    renderGoal();
    levelTag.textContent=levelName+level;
    experience.value=xp%100;
    count.textContent=xp%100+' / 100 XP';
    const unlock=perk(level+1)?level+1:level+2;
    preview.textContent=perk(unlock)?levelName+unlock+' · '+perk(unlock):t('Пройдено кіл · ','Laps completed · ')+routes;
    const prize=data.journey.awards.find(a=>!a.owned);
    if(prize)preview.textContent=t(prize.ua,prize.en)+'  ·  '+t('ще ','')+(prize.need-xp)+t(' XP',' XP left');
    info.textContent=t('Проходь ігри по черзі за 100 XP. Складніше золоте коло дає ще 50 XP. Новий маршрут о 00:00 UTC. Рівень і нагороди залишаються.',
      'Play in order for 100 XP. The harder gold lap adds 50 XP. New route at 00:00 UTC. Keep your level and rewards.');
    perks.replaceChildren();
    for(const [n,name] of rewards)node('li','',perks,(level>=n?'✓ ':'')+n+' · '+name);
    node('li','',perks,t('Кожні 2 рівні до 32-го · колір сяйва','Every 2 levels up to 32 · glow color'));
    showGlow(Math.min(colors.length,Math.floor(level/2)));
    label.textContent=step===6?t('Обидва кола пройдено · 150 XP','Both laps complete · 150 XP'):
      lap(step)+'   '+(step%3+1)+' / 3';
    stages.forEach(({game,goal,xp},i)=>{
      const {btn,sub,num}=adventures.get(game);
      const current=step<6&&step%3===i,done=step===6||step%3>i;
      btn.disabled=resting;
      btn.toggleAttribute('data-complete',done);
      btn.setAttribute('aria-current',current?'step':'false');
      num.textContent=done?'✓':i+1;
      sub.textContent=current?objective(game,goal)+'  ·  +'+xp+' XP':
        done?t('Пройдено · грати ще','Cleared · replay'):free+'  ·  '+t('Етап ','Stage ')+(i+1);
      if(games.children[i]!==btn)games.insertBefore(btn,games.children[i]);
    });
  }
  function missionFor(game,short){
    const {step,stages,level}=data.journey;
    const stage=stages[step%3];
    if(step===6||stage.game!==game)return;
    const payload={action:'journey',day:data.day,revision:data.pet.revision,step,game,goal:stage.goal};
    return {
      ...stage,short,heading:lap(step)+'  ·  '+(step%3+1)+' / 3',goalText:objective(game,stage.goal),
      async commit(){
        let receipt=null;
        await run(async()=>{
          const before=data.journey.routes;
          const result=await postJson('/world/daily',payload);
          accept(result);
          const j=result.journey;
          const next=j.step<6&&adventures.get(j.stages[j.step%3].game);
          const unlocked=j.level>level&&perk(j.level);
          const prizes=j.awards.filter(a=>a.owned&&a.need>j.xp-result.gained);
          const available=closet().items.find(i=>!i.owned&&i.routes>before&&i.routes<=j.routes);
          if(available)prizes.push({ua:'Можна купити «'+available.ua+'» · '+available.price+' OC',
            en:available.en+' available to buy · '+available.price+' OC'});
          const gift=prizes.map(a=>t(a.ua,a.en)).join(' · ');
          const caption=levelName+j.level+'  ·  '+j.xp+' XP';
          const bonus=result.earned?'  ·  +'+result.earned+' OC':'';
          const title=j.step===6?t('Обидва кола пройдено!','Both laps complete!'):
            j.step===3?t('Золоте коло відкрито!','Gold lap unlocked!'):t('Етап пройдено!','Stage cleared!');
          receipt={
            caption,awarded:!!result.gained,title:result.gained?title:t('Маршрут оновлено','Route updated'),
            text:result.gained?'+'+result.gained+' XP'+bonus+(gift?' · '+gift:unlocked?' · '+unlocked:''):
              result.expired?t('Почався новий день','A new day has started'):t('Збережений прогрес синхронізовано','Saved progress synced'),
            prizeLabel:available?t('Відкрити гардероб','Open wardrobe'):null,
            prizes:available?()=>openWardrobe(available.id):gift?()=>select(3):null,
            button:next&&!result.pet.rest?t('Далі · ','Next · ')+next.name:t('До Місо','Back to Miso'),
            proceed:next&&!result.pet.rest?()=>next.btn.click():null
          };
        });
        return receipt;
      }
    };
  }
  let endGame,loading=false;
  const adventures=new Map([
    ['express','express','pet-express',t('Неоновий експрес','Neon Express'),t('Рибок','Fish')],
    ['meadow','hunt','miso-night',t('Світлячки','Fireflies'),t('Вогників','Lights')],
    ['bay','bay','pet-bay',t('Перлинний рикошет','Pearl Ricochet'),t('Перлин','Pearls')]
  ].map(([game,id,file,name,short])=>{
    const btn=node('button','miso-'+id,games);
    const num=node('span','pet-index',btn);
    const intro=node('span','',btn);
    node('strong','',intro,name);
    const sub=node('small','',intro);
    const badge=node('span','pet-badge',btn);
    const medals=achievement(game);
    const arrow=node('span','miso-arrow',btn);
    arrow.innerHTML='<svg width="20" height="20" viewBox="0 0 20 20"><path fill="currentColor" d="M5 4Q5 1 8 3L17 9Q19 10 17 11L8 17Q5 19 5 16Z"/></svg>';
    arrow.setAttribute('aria-hidden','true');
    function exit(){
      endGame?.();
      endGame=null;
      renderBests();
      if(dlg.open){btn.focus({preventScroll:true});btn.scrollIntoView({block:'nearest'});}
      // Chaining stages can immediately start another game. Keep the
      // celebration pending until the player actually returns to care.
      queueMicrotask(()=>welcome(false));
    }
    btn.onclick=async()=>{
      if(busy||loading||endGame||data.pet.rest)return;
      loading=true;
      btn.setAttribute('aria-busy','true');
      try{
        const [{playGame},{create}]=await Promise.all([
          import(versioned('/static/pet-games.js')),import(versioned('/static/'+file+'.js'))
        ]);
        if(!dlg.open||home.hidden||!ball.hidden||busy||data.pet.rest)return;
        if(!model)throw Error();
        clearMoment();
        inspect(false);
        msg.textContent='';
        endGame=playGame({dialog:dlg,node,t,account,exit,
          mission:missionFor(game,short),level:data.journey.level,medals,onGold:firstGold,
          pet:model.player,create,reward:()=>claim(data.played?'fetch':'play',undefined,name)});
      }catch{
        msg.textContent=t('Не вдалося завантажити гру. Спробуй ще раз.','Could not load the game. Try again.');
      }finally{loading=false;btn.removeAttribute('aria-busy');}
    };
    return [game,{game,name,btn,num,sub,badge,medals}];
  }));
  home.append(bond,invite);
  field.after(mood);
  stats.after(care);
  care.after(journey);
  const ball=node('button','miso-ball',field);
  let throws=0;
  function stopGame() {
    home.classList.remove('tossing');
    ball.hidden=true;
    nap.disabled=false;
    throws=0;
    model?.play(false);
  }
  function toss() {
    const left=[1,0,2][throws];
    if(throws&&!matchMedia('(prefers-reduced-motion:reduce)').matches){
      const x=ball.offsetLeft,y=ball.offsetTop;
      requestAnimationFrame(()=>{
        if(ball.hidden)return;
        const dx=x-ball.offsetLeft,dy=y-ball.offsetTop;
        ball.animate([{transform:'translate('+dx+'px,'+dy+'px)'},
          {transform:'translate('+dx/2+'px,'+(dy/2-48)+'px) rotate(155deg)'},
          {transform:'rotate(320deg)'}],{duration:360,easing:'ease-out'});
      });
    }
    model?.play(true,[1,-1,0][throws]);
    ball.style.left=['12%','88%','50%'][left];
    ball.style.top=['72%','59%','82%'][left];
    ball.setAttribute('aria-label',t('М’ячик','Ball')+' '+(throws+1)+'/3');
    mood.textContent=t('Торкнись м’ячика · ','Tap the ball · ')+(throws+1)+'/3';
  }
  play.onclick=()=>{
    if(busy)return;
    clearMoment();
    inspect(false);
    msg.textContent='';
    home.classList.add('tossing');
    nap.disabled=invite.disabled=feed.disabled=play.disabled=true;
    ball.hidden=false;
    toss();
    ball.focus({preventScroll:true});
  };
  ball.onclick=()=>{
    if(busy)return;
    if(++throws===3) {
      stopGame();
      draw();
      claim(data.played?'fetch':'play');
    } else toss();
  };
  stopGame();
  const progress=node('p','',home);
  const box=node('button','miso-case',home);
  box.onclick=()=>claim('case');
  const holder=node('div','miso-dial',spin);
  const wheel=node('div','miso-wheel',holder);
  data.sectors.forEach((amount,i)=>{
    const label=node('strong','',wheel,'+'+amount);
    label.style.transform='rotate('+(90*i)+'deg) translateY(clamp(-65px,-8.5dvh,-44px)) rotate(calc('+(-90*i)+'deg + var(--counter,0deg)))';
  });
  const turn=node('button','miso-spin',spin,t('Обертати безкоштовно','Spin for free'));
  turn.onclick=()=>claim('spin');
  node('p','',spin,t('Один оберт на день. Кожна сума в OC має шанс 25%.','One daily spin. Each OC amount has a 25% chance.'));
  node('h2','',shop,t('Кераміка','Ceramics'));
  const shelf=node('div','miso-shelf',shop);
  const cards=data.decor.map(([key,ua,en],i)=>{
    const button=node('button','miso-vase',shelf);
    button.dataset.vase=key;
    paint(node('canvas','',button),key);
    node('strong','',button,t(ua,en));
    button.onclick=()=>choose(i);
    return node('span','',button);
  });
  node('p','',shop,t('У кімнаті можна поставити одну вазу. Заміна безкоштовна.','Display one vase at a time. Swap for free.'));
  const awardTitle=node('h2','',prizes);
  const awardHint=node('p','award-hint',prizes);
  const awardGrid=node('div','award-grid',prizes);
  const wearNote=node('p','award-note',prizes,t('Одяг для Iris, Dan, Nika й Alex видно в кімнаті та профілі. Зніми його, щоб повернути звичайний образ.',
    'Outfits appear in the room and profile on Iris, Dan, Nika and Alex. Remove one to restore your original look.'));
  const showRoom=node('button','award-room',prizes,t('Подивитись у кімнаті','View in room'));
  showRoom.onclick=()=>{
    if(busy)return;
    dlg.close();
    const wardrobe=document.querySelector('.profile-wardrobe[open]');
    if(wardrobe)root.closeLoftPanel('#world-room');
    else if(location.hash!=='#world-room')location.hash='#world-room';
  };
  function equip(slot,value){
    return run(async()=>{
      const result=await postJson('/world/daily',{action:'award',slot,value,day:data.day,revision:data.journey.equipped.revision});
      accept(result);
      msg.textContent=result.stale||result.expired?t('Колекцію оновлено. Обери ще раз.','Collection updated. Choose again.'):
        value?t('Нагороду застосовано','Reward equipped'):t('Знято','Removed');
    });
  }
  function miniature(el,key,slot){
    if(slot==='decor'){paint(node('canvas','',el),key);return;}
    const palette={surf:['#fbf3db','#145970','#64ecbf'],racer:['#e74220','#142444','#fff4e1'],dusk:['#392452','#191738','#eec671']}[key];
    const [body,base,trim]=palette;
    const pattern=key==='dusk'?'<circle cx="50" cy="42" r="12" fill="#764bae" stroke="'+trim+'" stroke-width="3"/>':
      '<path d="M25 34 '+(key==='surf'?'Q37 27 50 37T75 37':'L50 49 75 34')+'V79H25Z" fill="'+base+'" stroke="'+trim+'" stroke-width="4"/>';
    el.innerHTML='<svg aria-hidden="true" viewBox="0 0 100 90"><path d="M35 9 16 18 3 65 18 71 27 39V81H73V39L82 71 97 65 84 18 65 9Q50 24 35 9Z" fill="'+body+'" stroke="'+base+'" stroke-width="2"/>'+pattern+'<path d="M35 9Q50 25 65 9M5 63 19 68M81 68 95 63M26 78H74" stroke="'+base+'" stroke-width="5" fill="none"/>'+(key!=='surf'?'<path d="M50 17V79" stroke="#f9ce70" stroke-width="1.6"/>':'')+'</svg>';
  }
  const awardCards=data.journey.awards.map(({slot,key,ua,en})=>{
    const btn=node('button','prize-item',awardGrid);
    btn.dataset.item=key;
    const art=node('div','prize-art',btn);
    miniature(art,key,slot);
    node('b','',btn,t(ua,en));
    const status=node('small','',btn);
    btn.onclick=()=>{
      if(busy)return;
      const value=btn.getAttribute('aria-pressed')==='true'?'':key;
      if(slot==='decor')claim('place',value);
      else equip(slot,value);
    };
    return item=>{
      const selected=(slot==='decor'?data.placed:data.journey.equipped[slot])===key;
      btn.disabled=!item.owned;
      btn.setAttribute('aria-pressed',String(selected));
      status.textContent=!item.owned?item.need+' XP':selected?t('✓ Зняти','✓ Remove'):
        slot==='decor'?t('Поставити','Display'):t('Вдягнути','Wear');
    };
  });
  function drawAwards(){
    const {awards,equipped,xp}=data.journey;
    const n=awards.filter(a=>a.owned).length;
    awardTitle.textContent=t('Мої нагороди','My rewards')+'  ·  '+n+' / '+awards.length;
    awardHint.textContent=xp+' XP  ·  '+(n===awards.length?t('Колекцію зібрано','Collection complete'):
      t('До наступної нагороди ','Next reward in ')+(awards[n].need-xp)+' XP');
    awards.forEach((a,i)=>awardCards[i](a));
    if(root.dataset.journeyWear!==equipped.wear){
      root.dataset.journeyWear=equipped.wear;
      root.dispatchEvent(new Event('journey-dress'));
    }
  }
  const more=node('a','',shop,t('Одяг і речі →','Clothes and items →'));
  more.href='/shop';
  const outfits=node('button','pet-prizes',prizes);
  awardHint.after(outfits);
  outfits.onclick=()=>openWardrobe();
  clothes.onclick=()=>panel.hidden?openWardrobe():leaveWardrobe();
  function leaveWardrobe(toGames=false){
    if(busy)return;
    select(0);
    if(toGames){
      const target=games.querySelector('[aria-current=step]')||games;
      target.scrollIntoView({block:'center'});
      target.focus({preventScroll:true});
    }else clothes.focus({preventScroll:true});
  }
  function restore(){
    if(portrait.parentNode!==field)field.prepend(portrait);
    model?.fitting(false);
    outfit();
  }
  async function openWardrobe(initial){
    if(opening||busy||!dlg.open||!panel.hidden)return;
    clearMoment();
    if(!ball.hidden){stopGame();draw();}
    opening=true;
    try{
      if(!wardrobe){
        const {mountWardrobe}=await import(versioned('/static/pet-wardrobe.js'));
        const sheet='url("'+versioned('/static/miso-collection.webp')+'")';
        const art={
          natural:{sheet,corner:'0% 0%'},
          moon:{sheet,corner:'100% 0%'},
          lantern:{sheet,corner:'0% 100%',video:versioned('/static/miso-lantern.mp4')},
          aurora:{sheet,corner:'100% 100%',video:versioned('/static/miso-aurora.mp4')}
        };
        for(const i of closet().items){
          if(i.kind==='coat')art[i.id]={sheet:'url("'+versioned('/static/miso-'+i.id+'.webp')+'")',corner:'50% 50%'};
        }
        wardrobe=mountWardrobe({pet:petId,art,dialog:dlg,panel,portrait,t,node,
          read:()=>data,leave:leaveWardrobe,busy:()=>busy,apply:applyLook,
          setGoal(value,status){
            run(async()=>{
              const result=await postJson('/world/daily',{action:'pet_goal',day:data.day,pet:petId,
                value,previous:closet().goal});
              accept(result);
              status.textContent=result.stale||result.expired?t('Дані оновлено. Обери ще раз.','Updated. Choose again.'):
                value?t('Ціль збережено. Прогрес видно на вкладці Місо.','Goal saved. Track progress on Miso’s tab.'):
                t('Ціль скасовано.','Goal cleared.');
            });
          },
          preview(live,id){
            if(!live){restore();return;}
            model?.fitting(true);
            model?.coat(outfitColors[id]??0,id);
          }
        });
      }
      if(!dlg.open||busy||endGame)return;
      inspect(false);
      for(const {panel} of panes)panel.hidden=true;
      tabs.hidden=note.hidden=true;
      dlg.classList.add('dressing');
      clothes.textContent=t('‹ До Місо','‹ Back');
      clothes.setAttribute('aria-label',t('Повернутися до Місо','Back to Miso'));
      msg.textContent='';
      panel.after(msg);
      wardrobe.open(initial);
      dlg.scrollTop=0;
    }catch{
      select(0);
      msg.textContent=t('Не вдалося відкрити гардероб.','Could not open wardrobe.');
    }finally{opening=false;}
  }
  function applyLook(item,status){
    run(async()=>{
      const label=t(item.ua,item.en);
      status.textContent='';
      if(!item.owned){
        const remaining=data.balance-item.price;
        if(remaining<0){
          status.textContent=t('Бракує ','Need ')+(-remaining)+t(' OC. Грай із Місо або обертай колесо.',' OC. Play with Miso or spin the wheel.');
          return;
        }
        const question=t('Купити «'+label+'» за '+item.price+' тестових OC? Залишиться ',
          'Buy '+label+' for '+item.price+' test OC? Remaining balance ')+remaining+' OC.';
        if(!await confirmSheet(question,t('Купити','Buy'))||!dlg.open||panel.hidden)return;
        const idem=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
        const receipt=await postJson('/shop/buy',{field:'pet_outfit',value:petId+':'+item.id,total:item.price,idem});
        if(!receipt.ok)throw Error();
        await refresh();
        status.textContent=t('Додано до гардероба. Тепер можна вдягнути.','Added to your wardrobe. Ready to wear.');
        return;
      }
      const result=await postJson('/world/daily',{action:'wear_pet',day:data.day,pet:petId,value:item.id,revision:closet().revision});
      accept(result);
      status.textContent=result.stale||result.expired?t('Дані оновлено. Обери ще раз.','Updated. Choose again.'):
        t('Вдягнено · ','Wearing · ')+label;
    });
  }
  function resetWardrobe(){
    if(panel.hidden)return;
    dlg.classList.remove('dressing');
    tabs.hidden=note.hidden=false;
    clothes.textContent=t('Гардероб','Wardrobe');
    clothes.setAttribute('aria-label',wardrobeName);
    wardrobe.close();
  }
  function select(active) {
    clearMoment();
    resetWardrobe();
    if(!ball.hidden){stopGame();draw();}
    if(zoom.getAttribute('aria-pressed')==='true')inspect(false);
    panes.forEach(({tab,panel},i)=>{
      tab.setAttribute('aria-pressed',String(active===i));
      panel.hidden=active!==i;
    });
    model?.refresh();
    dlg.scrollTop=0;
    if(active===0){care.after(msg);welcome(false);}
    else if(active===3)awardHint.after(msg);
    else note.before(msg);
    msg.textContent='';
    note.textContent=active===2?t('Тестові OC · без реальних оплат','Test OC · no real payments'):
      t('Новий день о 00:00 UTC · без втрати прогресу','Resets at 00:00 UTC · no streak required');
  }
  function draw() {
    clearMoment();
    const {fed,played,care,spin,days,cases,until,decor,placed}=data;
    const available=decor.filter(d=>!d[4]).length;
    balance.textContent=data.balance+' OC';
    mood.textContent=fed&&played?t('Місо муркоче','Miso is purring'):t('Привіт, я Місо','Hi, I’m Miso');
    const pet=data.pet;
    needs.forEach(update=>update(pet));
    const resting=!!pet.rest;
    if(resting)mood.textContent=t('Місо спить · ще ','Miso is sleeping · ')+Math.ceil(pet.rest/60)+t(' хв',' min left');
    else if(pet.food<45)mood.textContent=t('Місо зголоднів','Miso is hungry');
    else if(pet.energy<30)mood.textContent=t('Місо хоче подрімати','Miso needs a nap');
    else if(pet.mood<55)mood.textContent=t('Місо хоче гратися','Miso wants to play');
    else if(pet.mood>=90)mood.textContent=t('Місо в захваті','Miso is delighted');
    field.toggleAttribute('data-asleep',resting);
    nap.textContent=resting?t('Розбудити','Wake up'):t('Спати','Sleep');
    nap.setAttribute('aria-pressed',String(resting));
    model?.setSleep(resting);
    feed.disabled=resting||(fed&&pet.food>=85);
    invite.disabled=play.disabled=resting;
    renderRoute(resting);
    const next=[3,7,14,30].find(n=>n>days);
    const rank=days>=30?t('Нерозлучні','Inseparable'):days>=14?t('Найкращі друзі','Best friends'):
      days>=7?t('Друзі','Friends'):days>=3?t('Довіра','Trust'):t('Знайомство','Getting closer');
    affection.textContent=rank+' · '+days+(next?' / '+next:'')+t(' дн.',' days');
    meter.max=next||30;
    meter.value=days;
    feed.textContent=fed?(pet.food>=85?t('Ситий ✓','Fed ✓'):t('Перекус','Snack')):t('Годувати','Feed')+' +'+care+' OC';
    play.textContent=played?t('Ще раз','Play again'):t('М’ячик','Ball')+' +'+care+' OC';
    progress.textContent=!available?t('Усі вази зібрано. Кейси залишаться на майбутнє.','Collection complete. Cases stay in reserve.'):
      cases?t('У кейсі одна нова ваза. Шанс кожної — 1 з ','One new vase. Chance per vase is 1 in ')+available+'.':
      t('Годуй і грай. Днів догляду до кейса — ','Feed and play. Care days until next case — ')+until+
      t('. Пропуски нічого не скидають.','. Missed days do not reset progress.');
    box.textContent=cases&&available?t('Відкрити кейс','Open case')+' · '+cases:t('Днів догляду · ','Care days · ')+days;
    box.disabled=!cases||!available;
    turn.disabled=!!spin;
    turn.textContent=spin?t('Сьогодні +','Today +')+spin+' OC':t('Обертати безкоштовно','Spin for free');
    wheel.style.setProperty('--counter',(spin?90*data.sectors.indexOf(spin):0)+'deg');
    wheel.style.transform='rotate('+(spin? -90*data.sectors.indexOf(spin):0)+'deg)';
    cards.forEach((label,i)=>{
      const [key,,,price,owned]=decor[i];
      label.textContent=placed===key?t('Прибрати','Remove'):owned?t('Поставити','Display'):price+' OC';
      label.parentNode.toggleAttribute('data-owned',owned);
      label.parentNode.setAttribute('aria-pressed',String(placed===key));
    });
    drawAwards();
    outfits.textContent=wardrobeName+'  ·  '+closet().items.filter(i=>i.owned).length+' / '+closet().items.length+'  ›';
    if(panel.hidden)outfit();
    else wardrobe?.draw();
    roomPiece.hidden=!placed;
    if(placed&&vessel.dataset.key!==placed) {
      paint(vessel,placed);
      vessel.dataset.key=placed;
    }
  }
  function accept(result) {
    if(!result.ok||!Array.isArray(result.decor))throw Error();
    data=result;
    scheduleWake();
    root.dispatchEvent(new CustomEvent('world-daily',{detail:data}));
    draw();
  }
  function scheduleWake(){
    clearTimeout(restTimer);
    if(data.pet.rest)restTimer=setTimeout(()=>{
      if(!busy&&!document.hidden)run(visit);
    },1000*Math.min(dlg.open?60:600,data.pet.rest)+250);
  }
  const refresh=async()=>accept(await postJson('/world/daily',{action:'state'}));
  async function visit(){
    await refresh();
    welcome(true);
  }
  async function run(work) {
    if(busy)return;
    busy=true;
    msg.textContent='';
    dlg.setAttribute('aria-busy','true');
    try {await work();}
    catch(error) {
      try {await refresh();} catch {}
      msg.textContent=error.rejected?error.message:t('Перевір баланс і з’єднання.','Check your balance and connection.');
    } finally {
      busy=false;
      dlg.removeAttribute('aria-busy');
    }
  }
  function claim(action,value,gameName) {
    return run(async()=>{
      const result=await postJson('/world/daily',{action,value,day:data.day,opened:data.opened,revision:data.pet.revision});
      const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
      if(action==='spin'&&result.earned&&animate&&wheel.animate) {
        const end=1080-90*result.sectors.indexOf(result.spin);
        await wheel.animate([{transform:'rotate(0deg)'},{transform:'rotate('+end+'deg)'}],
          {duration:1250,easing:'cubic-bezier(.2,.7,.15,1)'}).finished.catch(()=>{});
      }
      accept(result);
      if(action==='wake'&&!result.stale&&!result.expired)welcome(true);
      if(result.expired)msg.textContent=t('Почався новий день. Обери дію ще раз.','A new day started. Try again.');
      else if(result.stale)msg.textContent=t('Стан Місо оновлено. Спробуй ще раз.','Miso was updated. Try again.');
      else if(action==='fetch'&&gameName&&!result.replay)msg.textContent=gameName+t(' · зіграно',' · played');
      else if(action==='fetch'&&!result.replay)msg.textContent=t('Місо зловив м’ячик!','Miso caught the ball!');
      else if(action==='snack'&&!result.replay)model?.feed();
      else if(result.replay)msg.textContent=t('Уже отримано','Already claimed');
      else if(result.prize) {
        select(2);
        const [,ua,en]=data.decor.find(d=>d[0]===result.prize);
        msg.textContent=t('З кейса · ','From your case · ')+t(ua,en);
      } else if(result.earned) {
        msg.textContent='+'+result.earned+' OC';
        if(action==='feed')model?.feed();
      } else if(action==='place')msg.textContent=result.placed?t('Декор у кімнаті','Decor displayed'):t('Декор прибрано','Decor removed');
    });
  }
  function choose(i) {
    const [key,ua,en,price,owned]=data.decor[i];
    if(owned)return claim('place',key===data.placed?'':key);
    run(async()=>{
      if(price>data.balance) {
        msg.textContent=t('Бракує ','Need ')+(price-data.balance)+t(' OC. Грай із Місо або обертай колесо.',' OC. Play with Miso or spin the wheel.');
        return;
      }
      const prompt=t('Ваза «'+ua+'» за '+price+' тестових OC. Залишиться ',en+' vase for '+price+' test OC. Remaining balance ')+(data.balance-price)+' OC.';
      if(!await confirmSheet(prompt,t('Купити','Buy'))||!dlg.open)return;
      const idem=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
      const receipt=await postJson('/shop/buy',{field:'decor',value:key,total:price,idem});
      if(!receipt.ok)throw Error();
      await refresh();
      msg.textContent=t('У колекції · ','In collection · ')+t(ua,en);
    });
  }
  root.showGameAwards=()=>{
    if(busy||dlg.open)return;
    select(3);dlg.showModal();dlg.scrollTop=0;
    run(refresh);
  };
  root.dispatchEvent(new Event('journey-ready'));
  launch.onclick=()=>{
    if(busy)return;
    invite.hidden=!model||room.hidden||!room.clientWidth;
    select(0);
    dlg.showModal();
    dlg.scrollTop=0;
    run(visit);
  };
  document.addEventListener('visibilitychange',()=>{
    if(!document.hidden&&!busy&&!endGame&&ball.hidden&&(dlg.open||data.pet.rest))run(visit);
  });
  dlg.addEventListener('close',()=>{
    clearMoment();
    resetWardrobe();
    endGame?.();
    endGame=null;
    if(!ball.hidden){stopGame();draw();}
    if(zoom.getAttribute('aria-pressed')==='true')inspect(false);
  });
  window.addEventListener('hashchange',()=>{if(location.hash!=='#world-room'&&dlg.open)dlg.close();});
  select(0);
  draw();
  scheduleWake();
}
