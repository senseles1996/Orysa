// Miso is a free room companion. Only the server updates care and daily rewards.
export function install(root,hero,t,paint) {
  let data=JSON.parse(root.dataset.collection).daily, busy=false;
  // Wardrobe, journey and the daily allowance belong to the account. The
  // selected animal owns its needs, memories, friendship and game records.
  const companion=()=>data.companion||'miso';
  const names={miso:t('Місо','Miso'),luna:t('Луна','Luna'),leo:t('Лео','Leo'),dachshund:t('Бруно','Bruno')};
  const nameOf=(form='nom')=>companion()==='luna'&&form!=='nom'?
    t({acc:'Луну',gen:'Луни',ins:'Луною',dat:'Луні'}[form],'Luna'):names[companion()];
  const friendship=()=>data.pet.friendship?.days??data.days;
  const daily=payload=>postJson('/world/daily',{...payload,companion:companion(),companionRevision:data.companionRevision??0});
  const avatar=(el,image)=>el.style.setProperty('--face','url("'+versioned('/static/'+image+'.webp')+'")');
  const face={miso:'miso',luna:'miso-silver',leo:'miso-amber',dachshund:'dachshund'};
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
  dlg.setAttribute('aria-label',t('Компаньйони й декор','Companions and decor'));
  dlg.style.setProperty('--pet-landscapes','url("'+versioned('/static/miso-journey.webp')+'")');
  const head=node('header','',dlg);
  const balance=node('strong','',head);
  const picker=node('button','pet-picker',head);
  const clothes=node('button','pet-open',head,t('Гардероб','Wardrobe'));
  clothes.setAttribute('aria-label',t('Гардероб','Wardrobe'));
  const close=node('button','miso-x',head,'×');
  close.setAttribute('aria-label',t('Закрити','Close'));
  close.onclick=()=>closeCare();
  const friends=node('section','pet-friends',dlg);
  friends.id='pet-friends';
  friends.hidden=true;
  picker.setAttribute('aria-controls',friends.id);
  picker.setAttribute('aria-expanded','false');
  node('h2','',friends,t('Мої компаньйони','My companions'));
  node('p','',friends,t('Кожен росте у своєму темпі. Обери, з ким проведеш час сьогодні.',
    'Each grows at their own pace. Choose who to spend time with today.'));
  const favorites={miso:'bay',luna:'meadow',leo:'express',dachshund:'express'};
  const cardsByPet=['miso','dachshund'].map(id=>{
    const card=node('button','pet-friend',friends);
    card.dataset.companion=id;
    card.style.setProperty('--portrait','url("'+versioned('/static/chalet-'+id+'.webp')+'")');
    avatar(card,face[id]);
    const copy=node('span','',card);
    node('b','',copy,names[id]);
    const favorite=node('small','',copy);
    const goal=node('small','',copy);
    const check=node('span','pet-check',card);
    const value=node('b','',check);
    node('small','',check,t('турбота','care'));
    card.onclick=async()=>{
      if(busy)return;
      msg.textContent='';
      if(companion()!==id)await run(async()=>{
        const result=await daily({action:'switch_companion',day:data.day,value:id});
        accept(result);
        if(result.stale||result.expired){
          msg.textContent=t('Стан оновлено. Обери ще раз.','Updated. Please choose again.');
          return;
        }
      });
      if(!dlg.open||friends.hidden)return;
      if(msg.textContent){friends.append(msg);return;}
      select(0);
      picker.focus({preventScroll:true});
      welcome(true);
    };
    return {id,card,goal,favorite,value,check};
  });
  node('p','pet-shared',friends,t('Їжа та гра разом додають день дружби. Маршрут і монети спільні.',
    'Feed and play for a friendship day. Route and coins are shared.'));
  function drawFriends(){
    const id=companion();
    avatar(picker,face[id]);
    picker.textContent=nameOf();
    picker.hidden=!Array.isArray(data.companions);
    picker.setAttribute('aria-label',t('Змінити компаньйона · ','Change companion · ')+nameOf());
    for(const {id:key,card,goal,favorite,value,check} of cardsByPet){
      const item=data.companions?.find(p=>p.id===key);
      card.hidden=!item;
      if(!item)continue;
      card.setAttribute('aria-pressed',String(key===id));
      favorite.textContent=t('Гра · ','Game · ')+adventures.get(favorites[key]).name;
      const care=item.care||{};
      const done=[care.fed,care.played,care.washed].filter(Boolean).length;
      check.style.setProperty('--done',done*100/3+'%');
      value.textContent=done+'/3';
      goal.textContent=t('Днів дружби ','Days together ')+(item.days||0)+' · '+
        (item.sleeping?t('Спить','Sleeping'):done===3?t('Усе зроблено','All done'):!care.fed?t('Час їсти','Feed'):
         !care.played?t('Пограймо','Play'):t('Час купатися','Bath time'));
    }
  }
  picker.onclick=()=>{
    if(busy||loading||opening||endGame)return;
    if(chLocked)return;
    const show=friends.hidden;
    select(0);
    if(!show)return;
    chalet.inert=true;
    picker.setAttribute('aria-expanded','true');
    tabs.hidden=home.hidden=true;
    friends.hidden=false;
    friends.append(msg);
    model?.refresh();
    run(refresh);
  };
  dlg.addEventListener('cancel',e=>{
    e.preventDefault();
    if(!friends.hidden){select(0);picker.focus();}
    else closeCare();
  });
  const tabs=node('div','miso-tabs',dlg);
  const panes=[t('Догляд','Care'),t('Колесо','Wheel'),t('Декор','Decor'),t('Призи','Prizes')].map((label,i)=>{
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
  room.setAttribute('aria-label',t('Догляд','Care'));
  room.setAttribute('aria-haspopup','dialog');
  room.onclick=()=>openCare(room);
  const portrait=node('button','miso-cat',field);
  portrait.disabled=true;
  portrait.setAttribute('aria-label',nameOf());
  const activity=node('span','miso-activity',field);
  const fireflies=node('span','miso-fireflies',field);
  fireflies.setAttribute('aria-hidden','true');
  for(let i=0;i<2;i++)node('i','',fireflies);
  const spark=node('button','miso-firefly',field);
  spark.setAttribute('aria-label',t('Показати світлячка','Show a firefly'));
  spark.onclick=()=>{
    if(busy||data.pet.rest||home.classList.contains('tossing')||!model)return;
    model.express('firefly');
    if(!reduced.matches)spark.animate([
      {transform:'translateY(0)'},{transform:'translateY(-22px) scale(1.26)',offset:.32},
      {transform:'translateY(0)'}],{duration:1860,easing:'ease-in-out'});
  };
  const nap=node('button','miso-nap',field);
  nap.onclick=()=>claim(data.pet.rest?'wake':'sleep');
  const zoom=node('button','miso-zoom',field);
  function inspect(on){
    zoom.setAttribute('aria-pressed',String(on));
    zoom.textContent=on?t('Віддалити','Zoom out'):t('Ближче','Zoom in');
    model?.inspect(on);
  }
  zoom.onclick=()=>inspect(zoom.getAttribute('aria-pressed')!=='true');
  const tip=node('small','miso-tip',field,nameOf());
  let model,restTimer;
  inspect(false);
  const stats=node('div','miso-stats',home);
  const needs=['food','energy','mood','health','love'].map((key,i)=>{
    const label=node('label','',stats,[t('Ситість','Food'),t('Енергія','Energy'),t('Настрій','Mood'),t('Здоров’я','Health'),t('Любов','Love')][i]);
    const count=node('b','',label);
    const bar=node('progress','',label);
    bar.max=100;
    // Health and love are server needs since Stage 3; responses from older
    // servers simply fall back to their neutral starts (90 / 70).
    const fallback={health:90,love:70}[key];
    return pet=>{
      const value=Number.isFinite(pet[key])?pet[key]:fallback;
      bar.value=value;
      count.textContent=value;
    };
  });
  // Стадія життя й характер (Етап 4) — окремі елементи ПОЗА блоком
  // потреб .miso-stats: там рівно п'ять смуг, і e2e це перевіряє.
  const stageLine=node('div','miso-stage-line',home);
  const stageTag=node('span','miso-stage-tag',stageLine);
  const charTag=node('span','miso-char-tag',stageLine);
  const bond=node('div','miso-bond',home);
  const affection=node('span','',bond);
  const meter=node('progress','',bond);
  meter.setAttribute('aria-label',t('Дружба з '+nameOf(),'Friendship with '+nameOf()));
  const invite=node('button','miso-invite',home,t('Покликати '+nameOf(),'Call '+nameOf()));
  const reply=node('div','miso-reply',hero);
  reply.setAttribute('role','status');
  invite.hidden=true;
  invite.onclick=()=>{
    if(busy||!model||home.classList.contains('tossing'))return;
    closeCare();
    model.call(friendship());
  };
  const petId='miso';
  const closet=()=>data.wardrobes[petId];
  const wardrobeName=()=>t('Гардероб '+nameOf('gen'),nameOf()+'’s wardrobe');
  let wardrobe,opening=false;
  const outfitColors={moon:2,lantern:9,aurora:3,amber:1,silver:2,chestnut:4,opal:5,lagoon:6,ember:7,nebula:8};
  function outfit(id=closet().equipped){
    if(companion()==='dachshund')id='natural';
    const color=outfitColors[id]??0;
    model?.coat(color,id);
    field.dataset.coat=String(color);
    if(id!=='natural'){
      const look=closet().items.find(i=>i.id===id);
      clothes.title=t(look.ua,look.en);
    }else clothes.title=wardrobeName();
  }
  outfit();

  import(versioned('/static/miso-3d.js')).then(({mountMiso})=>{
    model=mountMiso({room,portrait,dialog:dlg,home,hero,nap,tip,reply,url:versioned,t});
    model.companion?.(companion());
    outfit();
    model.setSleep(!!data.pet.rest);
    model.setActivity?.(data.pet.activity?.kind);
    invite.hidden=room.hidden||!!hero.querySelector('.pm-set:not([hidden],[data-frame="0"])');
  }).catch(()=>{
    room.hidden=invite.hidden=true;
    const photo=node('img','',portrait);
    photo.alt=nameOf();
    photo.src=versioned('/static/'+face[companion()]+'.webp');
    portrait.disabled=false;
    portrait.setAttribute('aria-label',nameOf());
  });
  const mood=node('h2','',home);
  mood.setAttribute('aria-live','polite');
  const care=node('div','miso-care',home);
  // Like personal bests, these memories belong to one pet and account on
  // this device. Never touch a shared key if the account ID is unavailable.
  const account=root.dataset.scan;
  const memoryKey=()=>'orysa:pet:v1:'+encodeURIComponent(companion())+':'+account+':';
  const memories={};
  function recall(name){
    const key=memoryKey()+name;
    if(account)try{return localStorage.getItem(key)??memories[key];}catch{}
    return memories[key];
  }
  function remember(name,value){
    memories[memoryKey()+name]=value;
    if(account)try{localStorage.setItem(memoryKey()+name,value);}catch{}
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
       endGame||opening||loading||home.classList.contains('tossing'))return;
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
    mood.textContent=gold?t(nameOf()+' святкує перше золото!',nameOf()+' celebrates your first gold!'):
      t(nameOf()+' радіє зустрічі!',nameOf()+' is happy to see you!');
    momentTimer=setTimeout(clearMoment,3900);
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    model?.express(mood.dataset.moment);
    if(gold&&field.animate){
      for(const [left,delay,drift] of [[17,0,-14],[65,170,14],[45,395,9],[79,620,10]]){
        const star=node('span','miso-spark',field,'✦');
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
  const feed=node('button','miso-feed',care);
  const play=node('button','miso-play',care);
  feed.onclick=()=>{if(!busy&&!data.pet.rest)claim(data.fed?'snack':'feed');};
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
    goalCard.hidden=companion()==='dachshund'||!item;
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
        const legacy=companion()==='miso'&&account&&game==='meadow'?localStorage.getItem('orysa:meadow:v1:'+account):null;
        if(account)score=Number(localStorage.getItem('orysa:game:v1:'+id+':'+encodeURIComponent(companion())+':'+account)??legacy)||0;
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
          const result=await daily(payload);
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
            button:next&&!result.pet.rest?t('Далі · ','Next · ')+next.name:t('До '+nameOf('gen'),'Back to '+nameOf()),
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
      if(busy||loading||endGame||data.pet.rest||home.hidden)return;
      loading=true;
      btn.setAttribute('aria-busy','true');
      try{
        const [{playGame},{create}]=await Promise.all([
          import(versioned('/static/pet-games.js')),import(versioned('/static/'+file+'.js'))
        ]);
        if(!dlg.open||home.hidden||home.classList.contains('tossing')||busy||data.pet.rest)return;
        if(!model)throw Error();
        clearMoment();
        inspect(false);
        msg.textContent='';
        endGame=playGame({dialog:dlg,node,t,account,exit,
          mission:missionFor(game,short),level:data.journey.level,medals,onGold:firstGold,
          pet:{...model.player,id:companion(),name:nameOf(),legacyKeys:companion()==='miso'?model.player.legacyKeys:null},create,reward:()=>claim(data.played?'fetch':'play',undefined,name)});
      }catch{
        msg.textContent=t('Не вдалося завантажити гру. Спробуй ще раз.','Could not load the game. Try again.');
      }finally{loading=false;btn.removeAttribute('aria-busy');}
    };
    return [game,{game,name,btn,num,sub,badge,medals}];
  }));
  // Keep the full growth and personality notes with the level details.
  title.after(stageLine);
  const story=node('p','pet-growth',track);
  stageLine.after(story);
  const preferred=node('button','pet-favorite',track);
  story.after(preferred);
  preferred.onclick=()=>adventures.get(favorites[companion()]).btn.click();
  home.append(invite);
  field.after(mood);
  stats.after(care);
  care.after(bond,journey);
  const ball=node('button','miso-ball',field);
  const bath=node('button','miso-bath',care);
  care.insertBefore(bath,play);
  const healBtn=node('button','miso-heal',care);
  care.insertBefore(healBtn,play);
  healBtn.onclick=()=>{if(!busy&&!data.pet.rest)claim('heal');};
  const routine=node('div','miso-routine',home);
  care.before(routine);
  const status=node('b','',routine);
  const instruction=node('span','',routine);
  // Журнал життя: окрема тиха секція під діями догляду — тепла історія
  // того, що Місо робив без власника і разом із ним (дані сервера:
  // data.journal, найновіші першими). Головний екран нею не перевантажуємо.
  const lifeJournal=node('section','miso-journal',home);
  node('h3','',lifeJournal,t('Журнал життя','Life journal'));
  const lifeList=node('ul','',lifeJournal);
  const lifeEmpty=node('p','miso-journal-empty',lifeJournal,
    t('Поки що тихо. Тут з’являться спогади про ваш час разом.',
      'Quiet for now. Memories of your time together will appear here.'));
  function journalWhen(at){
    const d=new Date(at*1000),now=new Date();
    const hm=d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
    if(d.toDateString()===now.toDateString())return t('сьогодні','today')+' · '+hm;
    if(new Date(now-864e5).toDateString()===d.toDateString())return t('вчора','yesterday')+' · '+hm;
    return d.toLocaleDateString([],{day:'numeric',month:'short'})+' · '+hm;
  }
  function renderJournal(){
    const entries=Array.isArray(data.journal)?data.journal:[];
    lifeList.replaceChildren(...entries.map(entry=>{
      const item=node('li','',lifeList);
      node('time','',item,journalWhen(entry.at));
      node('span','',item,t(entry.ua,entry.en));
      return item;
    }));
    lifeEmpty.hidden=entries.length>0;
  }
  // Гості (Етап 5): власник обирає, хто може заходити до Місо, і чи
  // можна гостям годувати. Налаштування серверні (data.pet.social);
  // старі відповіді без них показують типові значення брифа. Блок
  // стосується саме Місо — для інших улюбленців він схований.
  const guests=node('section','miso-guests',home);
  node('h3','',guests,t('Гості','Guests'));
  const guestRow=node('div','miso-guests-row',guests);
  const accessLabel=node('label','',guestRow,t('Хто може заходити','Who may visit'));
  const accessSel=node('select','',accessLabel);
  [['none',t('Ніхто','Nobody')],['friends',t('Лише друзі','Friends only')],
   ['all',t('Усі','Everyone')]].forEach(([value,label])=>{
    const opt=node('option','',accessSel,label);
    opt.value=value;
  });
  const feedLabel=node('label','miso-guests-feed',guestRow);
  const feedBox=node('input','',feedLabel);
  feedBox.type='checkbox';
  node('span','',feedLabel,t('Гостям можна годувати','Guests may feed'));
  const guestNote=node('p','miso-guests-note',guests,
    t('Гість може лише погладити й пригостити — і тільки раз на день.',
      'A guest can only pet and offer a treat — once a day.'));
  function renderSocial(){
    guests.hidden=companion()!=='miso';
    if(guests.hidden)return;
    const social=(data.pet&&data.pet.social)||{access:'friends',feed_ok:true};
    accessSel.value=['none','friends','all'].includes(social.access)?social.access:'friends';
    feedBox.checked=social.feed_ok!==false;
  }
  accessSel.onchange=()=>{if(!busy)claim('pet_access',accessSel.value);};
  feedBox.onchange=()=>{if(!busy)claim('pet_feed',feedBox.checked?1:0);};
  const exitCare=node('button','miso-stop',field,'×');
  exitCare.setAttribute('aria-label',t('Завершити','Finish'));
  const spa=node('button','miso-spa',field);
  const toy=node('span','miso-toy',dlg);
  toy.setAttribute('aria-hidden','true');
  const sound=careSound(node,field,t);
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  const fish='<svg aria-hidden="true" viewBox="0 0 48 40"><path fill="#ef8f70" d="M14 18Q29 0 45 19Q31 39 14 23L3 31Q8 20 3 9Z"/><path fill="#ffe3bc" d="M14 22Q29 25 45 19Q31 39 14 23Z"/><circle fill="#4d2444" cx="35" cy="17" r="2.3"/><path fill="none" stroke="#ffdbac" stroke-width="2.7" d="M24 11Q18 19 24 29M29 10Q23 19 29 29"/></svg>';
  const sponge='<svg aria-hidden="true" viewBox="0 0 48 40"><g transform="rotate(-14 24 22)"><rect fill="#e89754" x="3" y="11" width="42" height="25" rx="9"/><rect fill="#fee39a" x="3" y="8" width="42" height="22" rx="9"/><path stroke="#e7b26b" stroke-width="4" stroke-linecap="round" d="M12 18h1m7 5h1m2-9h1m8 6h1"/></g><circle cx="33" cy="7" r="5" fill="#96dcff"/><circle cx="41" cy="15" r="3" fill="#82d7f2"/></svg>';
  const towel='<svg aria-hidden="true" viewBox="0 0 48 40"><path fill="#8290d7" d="M6 9Q9 5 17 7L46 10L41 35L4 32Z"/><path fill="#ccf4f3" d="M4 8L34 4L38 32L6 35Z"/><path stroke="#6dc6ce" stroke-width="2" d="M6 27L37 24M6 30L37 27"/></svg>';
  const yarn='<svg aria-hidden="true" viewBox="0 0 48 40"><circle cx="24" cy="20" r="17" fill="#bb5577"/><path fill="none" stroke="#ffbb99" stroke-width="3.8" d="M11 12L32 33M9 19L24 36M16 7L37 28M22 5L39 22M10 25L18 33M29 5L39 15"/><path fill="none" stroke="#ffead0" stroke-width="2.4" d="M13 32Q14 13 36 9M16 34Q17 16 38 12"/></svg>';
  const tea='<svg aria-hidden="true" viewBox="0 0 48 40"><path fill="#7fb6d9" d="M8 14h26v8c0 8-5 13-13 13S8 30 8 22Z"/><path fill="none" stroke="#7fb6d9" stroke-width="3.4" d="M34 16c5-1 8 2 8 6s-3 7-8 6"/><path fill="none" stroke="#cfe8f7" stroke-width="2.6" stroke-linecap="round" d="M15 8c0-3 3-3 3-6M24 8c0-3 3-3 3-6"/></svg>';
  function labelCare(button,icon,label){
    button.innerHTML=icon;
    const [name,detail]=label.split('\n');
    node('span','',button,name);
    if(detail)node('small','',button,detail);
  }
  // Cleanliness is a server need now (pet.clean): the server clock fades it
  // and the bath action restores it, so every device shows the same coat.
  // The local bathAt value below is only a display cache for responses from
  // older servers. A bath still grants no XP, currency or care day.
  function freshness(){
    if(Number.isFinite(data.pet.clean))return data.pet.clean;
    const washed=Number(recall('bathAt'));
    return washed>0&&Number.isFinite(washed)?
      Math.max(20,100-Math.floor(Math.max(0,Date.now()-washed)/1800000)):68;
  }
  function routineStatus(){
    const clean=freshness();
    const {fed,played,washed=recall('bathDay')===data.day}=data.pet.care||data;
    const done=[fed,played,washed].filter(Boolean).length;
    status.textContent=done===3?t('День разом ✓','Together ✓'):t('Турбота ','Care ')+done+'/3';
    status.dataset.complete=String(done===3);
    labelCare(bath,sponge,t('Ванна\n','Bath\n')+clean+'%');
    bath.title=t('Купання · чистота '+nameOf('gen'),'Bath · '+nameOf()+' cleanliness');
    bath.disabled=!!data.pet.rest;
    const health=Number.isFinite(data.pet.health)?data.pet.health:90;
    labelCare(healBtn,tea,t('Чай\n','Tea\n')+health+'%');
    healBtn.title=t('Лікування · теплий чай і ковдра','Healing · warm tea and a blanket');
    healBtn.disabled=!!data.pet.rest||health>=80;

    // Respect a critical server wish before suggesting the next daily action.
    const wish=data.pet.wish?.action;
    const actions={
      wake:[nap,t('Потягни вгору, щоб розбудити','Slide up to wake '+nameOf())],
      sleep:[nap,t('Потягни «Спати» вниз для сну','Pull Sleep down for a nap')],
      heal:[healBtn,t('Зігрій '+nameOf('acc')+' чаєм і ковдрою','Offer warm tea and a blanket')],
      feed:[feed,t('Перетягни рибку до '+nameOf('gen'),'Drag the fish to '+nameOf())],
      bath:[bath,t('Вимий і витри лапки','Wash and dry those paws')],
      play:[play,t('Кинь '+nameOf('dat')+' м’ячик','Toss the ball to '+nameOf())]
    };
    const next=data.pet.rest?'wake':
      actions[wish]&&!actions[wish][0].disabled?wish:
      !fed&&!feed.disabled?'feed':!played?'play':!washed?'bath':null;
    const [tool,hint]=actions[next]||[null,t('Зіграємо? ','Play next? ')+adventures.get(favorites[companion()]).name];
    instruction.textContent=hint;
    preferred.hidden=!!data.pet.rest||['heal','sleep','feed','bath'].includes(wish);
    // Once fed, there is only one step left for a friendship day. Surface
    // the animal's game here without modifying the shared route or XP.
    if(fed&&!played&&!preferred.hidden)bond.after(preferred);
    else if(preferred.parentNode!==track)story.after(preferred);
    for(const button of [feed,bath,healBtn,play,nap])
      button.toggleAttribute('data-wanted',button===tool);
  }
  const follow=(x,y)=>model?.follow(x,y);
  const clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
  function aim(e){
    const rect=field.getBoundingClientRect();
    const x=(e.clientX-rect.left)/rect.width,y=(e.clientY-rect.top)/rect.height;
    follow(clamp(2*x-1,-1,1),clamp(2*y-1,-1,1));
    return {x,y};
  }
  function showTool(e,svg){
    if(toy.hidden){
      toy.innerHTML=svg;
      toy.hidden=false;
    }
    const area=dlg.getBoundingClientRect();
    toy.style.left=(e.clientX-area.left+dlg.scrollLeft)+'px';
    toy.style.top=(e.clientY-area.top+dlg.scrollTop)+'px';
  }
  function resetTouch(){
    toy.hidden=true;
    scene.style.removeProperty('filter');
    delete field.dataset.accept;
    delete field.dataset.drag;
    follow();
  }
  // Capture at the tool, keeping the portrait's swipe-to-rotate independent.
  // Preserve native taps, keyboard activation and the static poster fallback.
  let active=null;
  function handleDrag(button,drag,release,initial=false){
    let suppress=false;
    button.addEventListener('pointerdown',e=>{
      if(active||busy||button.disabled||!e.isPrimary||e.button!==0)return;
      suppress=false;
      button.setPointerCapture(e.pointerId);
      active={id:e.pointerId,button,x:e.clientX,y:e.clientY,at:e.timeStamp};
      if(initial)drag(e,active);
    });
    button.addEventListener('pointermove',e=>{
      if(active?.button!==button||active.id!==e.pointerId)return;
      if(!initial&&!suppress&&Math.hypot(e.clientX-active.x,e.clientY-active.y)<7)return;
      suppress=true;
      drag(e,active);
    });
    button.addEventListener('pointerup',e=>{
      if(active?.button!==button||active.id!==e.pointerId)return;
      const last=active;
      active=null;
      if(suppress||initial)release(e,last);
      resetTouch();
    });
    const cancel=e=>{
      if(active?.button===button&&active.id===e.pointerId){
        active.rollback?.();
        active=null;
        resetTouch();
        if(button===ball)toss();
      }
    };
    button.addEventListener('pointercancel',cancel);
    button.addEventListener('lostpointercapture',cancel);
    button.addEventListener('click',e=>{
      if((suppress||initial)&&e.detail){e.preventDefault();e.stopImmediatePropagation();}
    },true);
  }
  function nearCat(e){
    const r=portrait.getBoundingClientRect();
    return Math.hypot((e.clientX-r.left)/r.width-.5,(e.clientY-r.top)/r.height-.51)<.46;
  }
  handleDrag(feed,e=>{
    aim(e);
    showTool(e,fish);
    field.dataset.drag='fish';
    field.toggleAttribute('data-accept',nearCat(e));
  },e=>{
    if(nearCat(e))feed.click();
    else instruction.textContent=t('Відпусти рибку над '+nameOf('ins'),'Release the fish over '+nameOf());
  });
  function shade(e,start){
    return clamp((e.clientY-start.y)*(data.pet.rest?-1:1)/Math.min(94,field.clientHeight*.55),0,1);
  }
  handleDrag(nap,(e,start)=>{
    const amount=shade(e,start);
    field.dataset.drag='shade';
    scene.style.filter='brightness('+(data.pet.rest?.5+.5*amount:1-.55*amount)+')';
  },(e,start)=>{if(shade(e,start)>.55)nap.click();});

  let throws=0,frame=0;
  function stopGame(){
    cancelAnimationFrame(frame);
    frame=0;
    active=null;
    resetTouch();
    home.classList.remove('tossing','bathing');
    ball.hidden=exitCare.hidden=spa.hidden=true;
    spa.replaceChildren();
    delete spa.dataset.step;
    portrait.inert=false;
    nap.disabled=false;
    throws=0;
    model?.play(false);
  }
  function enter(kind){
    clearMoment();
    inspect(false);
    msg.textContent='';
    home.classList.add('tossing');
    home.classList.toggle('bathing',kind==='bath');
    nap.disabled=invite.disabled=feed.disabled=play.disabled=true;
    exitCare.hidden=false;
    portrait.inert=true;
    dlg.scrollTop=0;
  }
  exitCare.onclick=()=>{
    const back=ball.hidden?bath:play;
    stopGame();draw();
    back.focus({preventScroll:true});
  };
  // Each spot changes under the finger. Segment hits also count when touch
  // events are sparse, without treating two separate touches as one swipe.
  function bubbles(){
    spa.dataset.step='soap';
    for(const [x,y] of [[.34,.45],[.48,.46],[.61,.5],[.36,.63],[.52,.64],[.66,.64]]){
      const spot=node('span','miso-foam',spa);
      spot.style.left=x*100+'%';
      spot.style.top=y*100+'%';
      spot.setAttribute('aria-hidden','true');
    }
    bathPrompt();
  }
  function bathPrompt(){
    const soap=spa.dataset.step==='soap';
    const label=soap?t('Проведи губкою по цятках','Scrub the spots'):t('Витри піну рушником','Wipe off the foam');
    const n=spa.querySelectorAll('[data-foam]').length;
    mood.textContent=label+' · '+(soap?n:6-n)+'/6';
    spa.setAttribute('aria-label',mood.textContent);
  }
  function cleanSpot(spot){
    const soap=spa.dataset.step==='soap';
    if(spa.hidden||spot.hasAttribute('data-foam')===soap)return;
    spot.toggleAttribute('data-foam',soap);
    if(!soap)spot.hidden=true;
    sound.note(soap?520:850,soap?880:560);
    if(soap&&spa.querySelectorAll('[data-foam]').length===6){
      spa.dataset.step='dry';
      if(active)active.phase='finished';
    }else if(!soap&&!spa.querySelector('[data-foam]')){
      // A swipe can still be cancelled after the last spot, before pointerup.
      if(active){active.phase='finished';active.commit=finishBath;return;}
      finishBath();
      return;
    }
    bathPrompt();
  }
  function finishBath(){
    stopGame();draw();
    claim('bath');
    bath.focus({preventScroll:true});
  }
  function scrub(e,hand){
    if(hand.phase==='finished')return;
    if(!hand.rollback){
      const step=spa.dataset.step;
      const before=Array.from(spa.children,spot=>[spot,spot.hidden,spot.hasAttribute('data-foam')]);
      hand.rollback=()=>{
        spa.dataset.step=step;
        for(const [spot,hidden,foam] of before){
          spot.hidden=hidden;
          spot.toggleAttribute('data-foam',foam);
        }
        bathPrompt();
      };
    }
    const soap=spa.dataset.step==='soap';
    const x=e.clientX,y=e.clientY;
    aim(e);
    showTool(e,soap?sponge:towel);
    const dx=x-hand.x,dy=y-hand.y;
    for(const spot of spa.querySelectorAll(soap?':not([data-foam])':'[data-foam]')){
      const r=spot.getBoundingClientRect(),sx=r.x+r.width/2-hand.x,sy=r.y+r.height/2-hand.y;
      const portion=clamp((sx*dx+sy*dy)/(dx*dx+dy*dy||1),0,1);
      if(Math.hypot(sx-dx*portion,sy-dy*portion)<25)cleanSpot(spot);
    }
    hand.x=x;hand.y=y;
  }
  handleDrag(spa,scrub,(_,hand)=>hand.commit?.(),true);
  spa.onclick=()=>{
    const spot=spa.querySelector(spa.dataset.step==='soap'?':not([data-foam])':'[data-foam]');
    if(spot)cleanSpot(spot);
  };
  bath.onclick=()=>{
    if(busy||active||data.pet.rest)return;
    enter('bath');
    model?.play(false);
    spa.hidden=false;
    bubbles();
    spa.focus({preventScroll:true});
  };

  function placeBall(x,y){
    ball.style.left=(100*x)+'%';
    ball.style.top=(100*y)+'%';
    follow(2*x-1,2*y-1);
  }
  function toss(){
    model?.play(true,[1,-1,0][throws]);
    placeBall([.86,.14,.43][throws],[.62,.72,.21][throws]);
    ball.style.rotate='0deg';
    ball.setAttribute('aria-label',t('М’ячик','Ball')+' '+(throws+1)+'/3');
    mood.textContent=t('Кинь м’ячик до лапок · ','Flick the ball to the paws · ')+(throws+1)+'/3';
  }
  function catchBall(){
    frame=0;
    sound.note(330+throws*100,690+throws*100);
    model?.catchToy();
    if(++throws===3) {
      stopGame();
      draw();
      claim(data.played?'fetch':'play');
      play.focus({preventScroll:true});
    }else toss();
  }
  function throwBall(x,y,vx,vy){
    const w=field.clientWidth,h=field.clientHeight;
    const rx=22/w,ry=22/h;
    let last=performance.now(),age=0,angle=0;
    const caught=()=>Math.hypot((x-.5)*w,(y-.73)*h)<Math.min(h*.23,44);
    if(caught())return catchBall();
    if(reduced.matches)return toss();
    function fly(now){
      // Integrate delayed frames in short collision steps. Backgrounding the
      // app cancels the shot instead of advancing it while the player is away.
      let remaining=Math.min((now-last)/1000,.2);
      last=now;
      while(remaining>0){
        const dt=Math.min(remaining,1/120);
        remaining-=dt;
        age+=dt;
        vy+=3.8*dt;
        x+=vx*dt;y+=vy*dt;
        angle+=vx*dt*w/22;
        if(caught())return catchBall();
        if(x<rx||x>1-rx){vx*=-.74;x=clamp(x,rx,1-rx);}
        if(y<ry||y>1-ry){
          if(Math.abs(vy)>.65)sound.note(205,115);
          y=clamp(y,ry,1-ry);
          vy*=-.63;vx*=.86;
        }
      }
      placeBall(x,y);
      ball.style.rotate=angle+'rad';
      if(age<1.75)frame=requestAnimationFrame(fly);
      else{
        frame=0;
        toss();
        mood.textContent=t('Спробуй ближче до лапок','Try a little closer to the paws');
      }
    }
    frame=requestAnimationFrame(fly);
  }
  handleDrag(ball,(e,hand)=>{
    cancelAnimationFrame(frame);frame=0;
    const {x,y}=aim(e);
    placeBall(clamp(x,.07,.93),clamp(y,.14,.87));
    const dt=Math.max(10,e.timeStamp-hand.at)/1000;
    hand.vx=clamp((e.clientX-hand.x)/dt/field.clientWidth,-2.8,2.8);
    hand.vy=clamp((e.clientY-hand.y)/dt/field.clientHeight,-3.5,3.5);
    hand.x=e.clientX;hand.y=e.clientY;hand.at=e.timeStamp;
  },(e,hand)=>{
    const {x,y}=aim(e),speed=e.timeStamp-hand.at>95?0:1;
    throwBall(clamp(x,.07,.93),clamp(y,.14,.87),hand.vx*speed,hand.vy*speed);
  });
  play.onclick=()=>{
    if(busy||active||data.pet.rest)return;
    enter('ball');
    ball.hidden=false;
    toss();
    ball.focus({preventScroll:true});
  };
  ball.onclick=()=>{
    if(busy||frame||ball.hidden)return;
    const x=ball.offsetLeft/field.clientWidth,y=ball.offsetTop/field.clientHeight;
    if(reduced.matches)return catchBall();
    // A tap or keyboard activation assists with aiming, using the same arc.
    const duration=.43;
    throwBall(x,y,(.5-x)/duration,(.73-y)/duration-1.9*duration);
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
  const wearNote=node('p','award-note',prizes,t('Колір одягу змінюється в кімнаті та профілі. Зніміть річ, щоб повернути початковий вигляд.',
    'The outfit color changes in your room and profile. Remove the item to restore the original look.'));
  const showRoom=node('button','award-room',prizes,t('Подивитись у кімнаті','View in room'));
  showRoom.onclick=()=>{
    if(busy)return;
    const wardrobe=document.querySelector('.profile-wardrobe[open]');
    if(wardrobe){
      closeCare(false,false);
      root.closeLoftPanel('#world-room');
    }else if(location.hash!=='#world-room'){
      // Replace the care step when moving from the profile to the room;
      // an asynchronous Back must not race the deliberate room link.
      const replace=ownsCare();
      closeCare(false,false);
      if(replace){clearCare();location.replace('#world-room');}
      else location.hash='#world-room';
    }else closeCare();
  };
  function equip(slot,value){
    return run(async()=>{
      const result=await daily({action:'award',slot,value,day:data.day,revision:data.journey.equipped.revision});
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
    if(companion()==='dachshund')return;
    if(opening||busy||!dlg.open||!panel.hidden)return;
    if(!friends.hidden)select(0);
    clearMoment();
    if(home.classList.contains('tossing')){stopGame();draw();}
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
              const result=await daily({action:'pet_goal',day:data.day,pet:petId,
                value,previous:closet().goal});
              accept(result);
              status.textContent=result.stale||result.expired?t('Дані оновлено. Обери ще раз.','Updated. Choose again.'):
                value?t('Ціль збережено. Прогрес видно у вкладці «Догляд».','Goal saved. Track progress in Care’s tab.'):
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
      clothes.textContent=t('‹ До '+nameOf('gen'),'‹ Back');
      clothes.setAttribute('aria-label',t('Повернутися до '+nameOf('gen'),'Back to '+nameOf()));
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
          status.textContent=t('Бракує ','Need ')+(-remaining)+t(' OC. Грай із '+nameOf('ins')+' або обертай колесо.',' OC. Play with '+nameOf()+' or spin the wheel.');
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
      const result=await daily({action:'wear_pet',day:data.day,pet:petId,value:item.id,revision:closet().revision});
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
    clothes.setAttribute('aria-label',wardrobeName());
    wardrobe.close();
  }
  function select(active) {
    tabs.hidden=false;
    chalet.inert=false;
    friends.hidden=true;
    picker.setAttribute('aria-expanded','false');
    clearMoment();
    resetWardrobe();
    if(home.classList.contains('tossing')){stopGame();draw();}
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
    drawFriends();
    chPaint();
    outfits.hidden=clothes.hidden=companion()==='dachshund';
    const fallbackPhoto=portrait.querySelector(':scope > img');
    if(fallbackPhoto)fallbackPhoto.alt=nameOf();
    if(fallbackPhoto)fallbackPhoto.src=versioned('/static/'+face[companion()]+'.webp');
    launch.querySelector('span').textContent=nameOf();
    const line = document.querySelector('.miso-pet-card .miso-pet-line');
    if (line && data.pet.stage && data.pet.character) {
      const {stage,character} = data.pet;
      const title = document.createElement('strong');
      title.textContent = nameOf();
      line.replaceChildren(title, ' · '+t(stage.ua,stage.en)+' · '+t(character.ua,character.en));
      const moodLabel = line.parentElement.querySelector('.muted');
      const word = data.pet.moodWord;
      if (moodLabel && word) moodLabel.textContent = t('Настрій: ','Mood: ')+t(word.ua,word.en);
    }
    dlg.setAttribute('aria-label',t(nameOf()+' й декор',nameOf()+' and decor'));
    if(panel.hidden)clothes.setAttribute('aria-label',wardrobeName());
    room.setAttribute('aria-label',t('Відкрити догляд · ','Open care · ')+nameOf());
    portrait.setAttribute('aria-label',nameOf()+t('. Стрілки обертають модель','. Arrow keys rotate the model'));
    spark.setAttribute('aria-label',t('Показати '+nameOf('dat')+' світлячка','Show '+nameOf()+' a firefly'));
    meter.setAttribute('aria-label',t('Дружба з '+nameOf('ins'),'Friendship with '+nameOf()));
    invite.textContent=t('Покликати '+nameOf('acc'),'Call '+nameOf());
    const available=decor.filter(d=>!d[4]).length;
    balance.textContent=data.balance+' OC';
    mood.textContent=fed&&played?(companion()==='dachshund'?t('Бруно махає хвостом','Bruno is wagging his tail'):t(nameOf()+' муркоче',nameOf()+' is purring')):t('Привіт, я '+nameOf(),'Hi, I’m '+nameOf());
    const pet=data.pet;
    needs.forEach(update=>update(pet));
    // Стадія життя: серверне pet.stage; у старих відповідях без нього
    // стадію чесно виводимо з рівня подорожі за тими самими порогами.
    const stageKinds=['baby','junior','adult','wise'];
    const stageNames=companion()==='luna'?{baby:t('Малеча','Baby'),junior:t('Юніорка','Junior'),
      adult:t('Доросла','Adult'),wise:t('Мудра','Wise')}:{baby:t('Малюк','Baby'),junior:t('Юніор','Junior'),
      adult:t('Дорослий','Adult'),wise:t('Мудрий','Wise')};
    const journeyLevel=data.journey?.level||1;
    const fallbackStage=stageKinds[journeyLevel>=20?3:journeyLevel>=10?2:journeyLevel>=5?1:0];
    const stage=pet.stage||{kind:fallbackStage,progress:0,next:null};
    stageTag.textContent=t('Стадія · ','Stage · ')+stageNames[stage.kind]+
      (stage.next?t(' · до стадії «',' · to stage “')+stageNames[stage.next.kind]+'» · '+
        Math.round((stage.progress||0)*100)+'%':'');
    // Характер: серверний ярлик із трьох осей; без pet.character ховаємо.
    if(pet.character){charTag.hidden=false;charTag.textContent=t('Характер · ','Character · ')+t(pet.character.ua,pet.character.en);}
    else charTag.hidden=true;
    const resting=!!pet.rest;
    const best=favorites[companion()];
    preferred.disabled=resting;
    preferred.textContent=(pet.care?.fed&&!pet.care.played?t('Гра для дружби · ','Finish today · '):
      t('Улюблена гра · ','Favorite game · '))+adventures.get(best).name+' ›';
    story.textContent=t('Ріст · ','Growth · ')+(stage.score||0)+t(' балів. Їжа й гра за один день додають 25 балів. XP маршруту отримує той, хто пройшов етап.',
      ' points. Feed and play on the same day for 25 points. Route XP goes toward the active companion’s growth.');
    if(resting)mood.textContent=t(nameOf()+' спить · ще ',nameOf()+' is sleeping · ')+Math.ceil(pet.rest/60)+t(' хв',' min left');
    else if(pet.wish&&pet.wish.kind==='content'&&pet.mood>=90)mood.textContent=t(nameOf()+' в захваті',nameOf()+' is delighted');
    else if(pet.wish)mood.textContent=t(pet.wish.ua,pet.wish.en);
    else if(pet.food<45)mood.textContent=t(nameOf()+' хоче їсти',nameOf()+' is hungry');
    else if(pet.energy<30)mood.textContent=t(nameOf()+' хоче подрімати',nameOf()+' needs a nap');
    else if(pet.mood<55)mood.textContent=t(nameOf()+' хоче гратися',nameOf()+' wants to play');
    else if(pet.mood>=90)mood.textContent=t(nameOf()+' в захваті',nameOf()+' is delighted');
    // Свято переходу стадії — поверх звичайного підпису настрою.
    if(stage.celebration&&!resting)mood.textContent=t(nameOf()+' росте · ',nameOf()+' grew up: ')+stageNames[stage.kind]+'!';
    field.toggleAttribute('data-asleep',resting);
    nap.textContent=resting?t('Розбудити','Wake up'):t('Спати','Sleep');
    nap.setAttribute('aria-pressed',String(resting));
    model?.setSleep(resting);
    const kind=resting?'sleeping':pet.activity?.kind;
    const activityName={
      welcome:t('Радіє тобі','Welcome'),window:t('Біля вікна','At the window'),
      play_ball:t('Грається','Playing'),stroll:t('Досліджує','Exploring'),
      morning_groom:t('Вмивається','Washing'),groom:t('Чепуриться','Grooming'),
      daydream:t('Мріє','Dreaming'),bowl:t('Чекає їжі','At the bowl'),
      sun_nap:t('На сонечку','Sunbathing'),dozing:t('Дрімає','Dozing'),
      night_sleep:t('Солодкі сни','Dreaming'),sleeping:t('Відпочиває','Resting')
    }[kind];
    activity.textContent=activityName||'';
    activity.hidden=!activityName;
    field.dataset.activity=kind||'idle';
    model?.setActivity?.(kind);
    feed.disabled=resting||(fed&&pet.food>=85);
    invite.disabled=play.disabled=resting;
    renderRoute(resting);
    const together=friendship();
    const next=[3,7,14,30].find(n=>n>together);
    const rank=together>=30?t('Нерозлучні','Inseparable'):together>=14?t('Найкращі друзі','Best friends'):
      together>=7?t('Друзі','Friends'):together>=3?t('Довіра','Trust'):t('Знайомство','Getting closer');
    affection.textContent=stageNames[stage.kind]+' · '+rank+' · '+together+(next?' / '+next:'')+t(' дн.',' days');
    meter.max=next||30;
    meter.value=together;
    labelCare(feed,fish,fed?(pet.food>=85?t(companion()==='luna'?'Сита ✓':'Ситий ✓','Fed ✓'):t('Перекус','Snack')):t('Їжа','Feed')+'\n+'+care+' OC');
    labelCare(play,yarn,played?t('Ще раз','Play again'):t('М’ячик','Ball')+'\n+'+care+' OC');
    routineStatus();
    progress.textContent=!available?t('Усі вази зібрано. Кейси залишаться на майбутнє.','Collection complete. Cases stay in reserve.'):
      cases?t('У кейсі одна нова ваза. Шанс кожної — 1 з ','One new vase. Chance per vase is 1 in ')+available+'.':
      t('Годуй і грай. Днів догляду до кейса — ','Feed and play. Care days until next case — ')+until+
      t('. Пропуски нічого не скидають.','. Missed days do not reset progress.');
    box.textContent=cases&&available?t('Відкрити кейс','Open case')+' · '+cases:t('Днів догляду · ','Care days · ')+days;
    box.disabled=!cases||!available;
    renderJournal();
    renderSocial();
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
    outfits.textContent=wardrobeName()+'  ·  '+closet().items.filter(i=>i.owned).length+' / '+closet().items.length+'  ›';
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
    model?.companion?.(companion());
    scheduleWake();
    root.dispatchEvent(new CustomEvent('world-daily',{detail:data}));
    draw();
  }
  function scheduleWake(){
    clearTimeout(restTimer);
    // Refresh an open, idle portrait on the energy clock. Sleep keeps
    // its existing minute countdown, and hidden pages never poll.
    if(document.hidden||(!data.pet.rest&&!dlg.open))return;
    const remaining=(data.pet.activity?.until||0)-Date.now()/1000;
    const delay=data.pet.rest?Math.min(dlg.open?60:600,data.pet.rest):
      remaining>0?Math.max(5,Math.min(300,remaining)):300;
    restTimer=setTimeout(()=>{
      if(document.hidden||(!dlg.open&&!data.pet.rest))return;
      if(busy||active||endGame||(dlg.open&&home.hidden)||home.classList.contains('tossing'))scheduleWake();
      else run(visit);
    },1000*delay+250);
  }
  const refresh=async()=>accept(await daily({action:'state'}));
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
      const result=await daily({action,value,day:data.day,opened:data.opened,revision:data.pet.revision});
      const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
      if(action==='spin'&&result.earned&&animate&&wheel.animate) {
        const end=1080-90*result.sectors.indexOf(result.spin);
        await wheel.animate([{transform:'rotate(0deg)'},{transform:'rotate('+end+'deg)'}],
          {duration:1250,easing:'cubic-bezier(.2,.7,.15,1)'}).finished.catch(()=>{});
      }
      // Count only a confirmed wash. An interrupted request or stale tab
      // must not mark today's routine complete.
      if(action==='bath'&&!result.stale&&!result.expired&&!result.replay&&result.pet?.clean===100){
        remember('bathAt',String(Date.now()));
        remember('bathDay',result.day);
      }
      accept(result);
      if(!result.stale&&!result.expired&&!result.replay&&dlg.open&&!home.hidden){
        if(action==='wake'){welcome(true);sound.note(330,660,.34);}
        if(action==='sleep')sound.note(440,220,.6);
        if(action==='feed'||action==='snack'){
          sound.note(225,150,.1);sound.note(335,185,.14,.12);sound.note(495,795,.23,.31);
        }
      }
      if(result.expired)msg.textContent=t('Почався новий день. Обери дію ще раз.','A new day started. Try again.');
      else if(result.stale)msg.textContent=t('Стан '+nameOf('gen')+' оновлено. Спробуй ще раз.',nameOf()+' was updated. Try again.');
      else if(action==='fetch'&&gameName&&!result.replay)msg.textContent=gameName+t(' · зіграно',' · played');
      else if(action==='fetch'&&!result.replay)msg.textContent=t(companion()==='luna'?'Луна зловила м’ячик!':nameOf()+' зловив м’ячик!',nameOf()+' caught the ball!');
      else if(action==='snack'&&!result.replay)model?.feed();
      else if(action==='bath'&&!result.replay){
        msg.textContent=t('М’яка й пухнаста шерстка!','All soft and fluffy!');
        model?.express('reunion');if(companion()!=='dachshund')sound.purr();
      }
      else if(action==='heal'&&!result.replay){
        msg.textContent=t('Теплий чай і ковдра — '+nameOf()+' одужує','Warm tea and a blanket — '+nameOf()+' is recovering');
        model?.express('reunion');if(companion()!=='dachshund')sound.purr();
      }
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
        msg.textContent=t('Бракує ','Need ')+(price-data.balance)+t(' OC. Грай із '+nameOf('ins')+' або обертай колесо.',' OC. Play with '+nameOf()+' or spin the wheel.');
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
  // The care sheet is one local history step. Both the on-screen close
  // control and the phone's Back gesture return to the exact same room or
  // profile. The 3D animal and the named shortcut are distinct launchers.
  // The rewards sheet opened from the wardrobe retains its nested-dialog
  // navigation, rather than consuming the wardrobe's history entry.
  const savedStep=history.state?.orysaCompanionCare;
  // The chalet is the front door to care. Existing 3D, wardrobe, games and
  // history stay mounted, sharing one server-owned state and action queue.
  const chalet=node('section','ch-room',dlg);
  chalet.hidden=true;
  const backHome=node('button','ch-home',home,t('‹ Кімната','‹ Room'));
  care.after(backHome);
  backHome.setAttribute('aria-label',t('До кімнати','Back to room'));
  backHome.onclick=()=>{if(!busy&&!endGame&&!loading&&!opening){select(0);showChalet(true);}};
  const chBond=node('button','ch-bond',chalet);
  const tools=node('div','ch-tools',chalet);
  const soundKey=node('button','ch-sound',tools);
  const chMore=node('button','ch-more',tools);
  chMore.setAttribute('aria-label',t('Догляд, декор і 3D','Care, decor and 3D'));
  chMore.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M5 11V7q0-4 4-4h6q4 0 4 4v4M3 18v3m18-3v3M5 19q-4 0-4-4v-3a2.5 2.5 0 0 1 5 0v2h12v-2a2.5 2.5 0 0 1 5 0v3q0 4-4 4Z"/></svg>';
  const speaker=field.querySelector('.miso-audio');
  function chSound(){
    soundKey.hidden=speaker.hidden;
    soundKey.innerHTML=speaker.innerHTML;
    soundKey.setAttribute('aria-label',speaker.getAttribute('aria-label'));
    soundKey.setAttribute('aria-pressed',speaker.getAttribute('aria-pressed'));
  }
  soundKey.onclick=()=>{speaker.click();chSound();};
  const bubble=node('div','ch-say',chalet);
  bubble.setAttribute('role','status');
  node('div','ch-shadow',chalet);
  const actor=node('button','ch-actor',chalet);
  const portraitArt=node('span','ch-portrait',actor);
  const reward=node('span','ch-heart',chalet,'♥');
  const chToy=node('button','ch-toy',chalet);
  const hint=node('span','ch-hint',chalet);
  const dock=node('div','ch-dock',chalet);
  const keys=[t('Їжа','Food'),t('Грати','Play'),t('Сон','Sleep'),t('Пригоди','Adventures')].map((title,i)=>{
    const key=node('button','ch-key',dock);
    key.dataset.index=i;
    node('i','',key);
    node('span','',key,title);
    return key;
  });
  const asset=key=>'url("'+versioned('/static/chalet-'+key+'.webp')+'")';
  const greetings={miso:t('Зіграємо?','Let’s play?'),leo:t('Кидай вище!','Throw it high!'),
    luna:t('Зловлю лапкою!','Watch my paws!'),dachshund:t('Кинеш м’ячик?','Throw the ball?')};
  let chMode=1,chDrag=null,chFrame=0,chTimer=0,chRound=0,chLocked=false,chSession=0;
  function chStop(){
    chSession++;
    actor.getAnimations().forEach(a=>a.cancel());
    actor.style.translate='';
    clearTimeout(chTimer);
    cancelAnimationFrame(chFrame);
    chLocked=false;
    chDrag=null;
    chToy.style.transform=actor.style.transform='';
    chalet.classList.remove('ch-flight');
    reward.getAnimations().forEach(a=>a.cancel());
  }
  function chPaint(){
    if(chalet.hidden)return;
    const asleep=!!data.pet.rest;
    keys[0].disabled=keys[1].disabled=asleep;
    if(asleep)chMode=2;
    else if(chMode===2)chMode=1;
    const id=companion();
    if(chalet.dataset.pet!==id){chStop();chRound=0;chalet.dataset.pet=id;portraitArt.style.backgroundImage=asset(id);}
    chBond.textContent='♥ '+t('Дружба · ','Friendship · ')+t('Рівень ','Level ')+(data.journey?.level||1);
    actor.setAttribute('aria-label',nameOf());
    keys[2].lastChild.textContent=asleep?t('Будити','Wake'):t('Сон','Sleep');
    keys.forEach((key,i)=>key.setAttribute('aria-pressed',String(chMode===i)));
    chalet.dataset.mode=chMode;
    chToy.hidden=asleep;
    hint.hidden=asleep;
    hint.textContent=chMode?t('Проведи вгору','Swipe up'):t('Піднеси миску','Drag the bowl');
    chToy.setAttribute('aria-label',chMode?t('Кинути м’ячик','Throw ball'):t('Нагодувати','Feed'));
    if(!chLocked){
      chalet.dataset.pose=asleep?'sleep':'ready';
      bubble.textContent=asleep?t('Солодких снів…','Sweet dreams…'):chMode?greetings[id]:t('Що смачненького?','What’s cooking?');
    }
  }
  function showChalet(on){
    chStop();
    chalet.hidden=!on;
    dlg.classList.toggle('chalet',on);
    if(on){
      chMode=1;
      chalet.style.setProperty('--room-art',asset('room'));
      chalet.style.setProperty('--icon-art',asset('icons'));
      chSound();
      chPaint();
      dlg.scrollTop=0;
    }
    model?.refresh();
  }
  function details(adventure=false){
    if(busy||chLocked)return;
    showChalet(false);
    select(0);
    if(adventure)journey.scrollIntoView({block:'start'});
    else backHome.focus({preventScroll:true});
  }
  chMore.onclick=()=>details();
  chBond.onclick=()=>details(true);
  keys[3].onclick=()=>details(true);
  function heart(){
    if(!reduced.matches)reward.animate([{opacity:0,transform:'translateY(10px)'},{opacity:1,offset:.28},{opacity:0,transform:'translateY(-65px)'}],{duration:1000});
    sound.note(490,700,.14);
  }
  actor.onclick=()=>{
    if(busy||chLocked||data.pet.rest)return;
    heart();
    bubble.textContent=t('Радий тебе бачити!','So good to see you!');
    if(!reduced.matches){
      actor.getAnimations().forEach(a=>a.cancel());
      const dog=companion()==='dachshund';
      const beats=dog?[0,-13,0,-6,0]:[0,-4,-7,-4,0];
      actor.animate(beats.map(y=>({translate:'-50% '+y+'px'})),
        {duration:dog?540:720,easing:'ease-in-out'});
    }
    clearTimeout(chTimer);
    chTimer=setTimeout(chPaint,1400);
  };
  for(const i of [0,1])keys[i].onclick=()=>{
    if(busy||chLocked||data.pet.rest)return;
    if(chMode===i){launchToy(0,0);return;}
    chStop();chMode=i;chPaint();
  };
  keys[2].onclick=async()=>{
    if(busy||chLocked)return;
    chStop();
    const session=chSession;
    await claim(data.pet.rest?'wake':'sleep');
    if(session===chSession){chPaint();if(msg.textContent)bubble.textContent=msg.textContent;}
  };
  function launchToy(dx,dy){
    if(chLocked||busy||data.pet.rest||chalet.hidden)return;
    chStop();
    chLocked=true;
    const session=chSession;
    const meal=chMode===0;
    if(meal&&data.fed&&data.pet.food>=85){
      chLocked=false;
      bubble.textContent=t('Дякую, досить!','Full, thanks!');
      chTimer=setTimeout(()=>{chMode=1;chPaint();},1600);
      return;
    }
    const w=chalet.clientWidth,h=chalet.clientHeight;
    const limit=w*.37;
    const speed=Math.min(1,Math.max(.32,-dy/(h*.42)));
    const impulse={miso:1,luna:.88,dachshund:.95,leo:1.08}[companion()]||1;
    let x=Math.min(limit,Math.max(-limit,dx)),y=Math.max(-h*.44,dy);
    let vx=Math.max(-w,Math.min(w,dx*2)),vy=-h*(.75+speed*.54)*impulse;
    let rolling;
    let last=performance.now(),elapsed=0,bounced=false;
    const gravity=h*3.25;
    chalet.classList.add('ch-flight');
    bubble.textContent=meal?t('Ням!','Yum!'):t('Ловлю!','Got it!');
    async function settle(){
      if(session!==chSession)return;
      chToy.style.transform=actor.style.transform='';
      chalet.classList.remove('ch-flight');
      chalet.dataset.pose='ready';
      heart();
      if(meal||++chRound>=3){
        if(!meal)chRound=0;
        await claim(meal?(data.fed?'snack':'feed'):(data.played?'fetch':'play'));
      }
      if(session!==chSession)return;
      chLocked=false;
      chPaint();
      bubble.textContent=meal?(msg.textContent||t('Смакота!','Delicious!')):
        chRound?t('Ще раз! · ','Again! · ')+chRound+'/3':(msg.textContent||t('Ура!','Yay!'));
      chTimer=setTimeout(chPaint,1750);
    }
    function step(now){
      if(session!==chSession)return;
      const dt=Math.max(0,Math.min(.05,(now-last)/1000));
      elapsed+=dt;last=now;
      let rotation=0;
      if(meal){
        const u=Math.min(1,elapsed*3);
        x=dx*(1-u)-w*.065*u;y=dy*(1-u)-h*.069*u;
        if(u===1)chalet.dataset.pose='eat';
        if(elapsed>.78){
          const back=Math.min(1,(elapsed-.78)/.36);
          x*=1-back;y*=1-back;
        }
      }else if(rolling){
        // On the final bounce, the paw sends the ball back along the rug.
        const progress=Math.min(1,(elapsed-rolling.start)/.54);
        x=rolling.x*(1-progress)**2;
        y=-h*.021*Math.sin(progress*Math.PI);
        rotation=rolling.angle+(x-rolling.x)/Math.max(1,chToy.offsetWidth/2)*180/Math.PI;
        if(progress>.33)chalet.dataset.pose='ready';
        if(!reduced.matches)actor.style.transform='translateX('+rolling.reach*(1-progress)+'px)';
      }else{
        rotation=elapsed*410;
        vy+=gravity*dt;x+=vx*dt;y+=vy*dt;
        if(Math.abs(x)>limit){x=Math.sign(x)*limit;vx*=-.68;}
        if(y< -h*.53){y=-h*.53;vy=Math.abs(vy)*.6;}
        if(y>=0&&vy>0){
          if(bounced)rolling={x,start:elapsed,angle:rotation,reach:x*.34};
          vy*=-.46;y=0;vx*=.72;
          sound.note(bounced?145:195,85,.1);
          bounced=true;
        }
        const leap=Math.max(0,Math.sin(Math.min(1,elapsed/.82)*Math.PI));
        chalet.dataset.pose=leap>.48?'jump':bounced?'eat':'ready';
        if(!reduced.matches)actor.style.transform='translate('+x*(bounced?.34:.37*leap)+'px,'+(-h*.07*leap)+'px)';
      }
      if(!reduced.matches)chToy.style.transform='translate('+x+'px,'+y+'px) rotate('+rotation+'deg)';
      const finished=meal ? elapsed>=1.14 : rolling && elapsed-rolling.start>=.54;
      if(reduced.matches ? elapsed>=.42 : finished)settle();
      else chFrame=requestAnimationFrame(step);
    }
    chFrame=requestAnimationFrame(step);
  }
  chToy.onpointerdown=e=>{
    if(e.button!==0||busy||chLocked||chDrag)return;
    chToy.setPointerCapture(e.pointerId);
    chDrag={id:e.pointerId,x:e.clientX,y:e.clientY};
  };
  chToy.onpointermove=e=>{
    if(chDrag?.id!==e.pointerId)return;
    const dx=e.clientX-chDrag.x,dy=e.clientY-chDrag.y;
    if(!reduced.matches){
      const reach=companion()==='miso'?14:21;
      actor.style.translate='calc(-50% + '+Math.max(-reach,Math.min(reach,dx*.19))+'px) 0';
    }
    chToy.style.transform='translate('+dx+'px,'+dy+'px)';
  };
  chToy.onpointerup=e=>{
    if(chDrag?.id!==e.pointerId)return;
    const {x,y}=chDrag;
    chDrag=null;actor.style.translate=chToy.style.transform='';
    const dx=e.clientX-x,dy=e.clientY-y;
    if(Math.hypot(dx,dy)<10||dy< -18)launchToy(dx,dy);
  };
  chToy.onlostpointercapture=()=>{if(chDrag){chDrag=null;actor.style.translate=chToy.style.transform='';}};
  chToy.onclick=e=>{if(!e.detail&&!chDrag&&!chLocked)launchToy(0,0);};
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&!chalet.hidden){chStop();chPaint();chSound();}});

  const careId=savedStep?.url===location.href&&typeof savedStep.id==='string'?
    savedStep.id:performance.timeOrigin+':'+performance.now();
  const ownsCare=()=>history.state?.orysaCompanionCare?.id===careId&&
    history.state.orysaCompanionCare.url===location.href;
  let careOrigin=null,returning=false;
  function clearCare(){
    if(history.state?.orysaCompanionCare?.id!==careId)return;
    const {orysaCompanionCare,...state}=history.state;
    try{history.replaceState(state,'',location.href);}catch{}
  }
  function restoreOrigin(){
    const target=careOrigin;
    if(!target?.isConnected||!target.getClientRects().length||dlg.open||
       document.querySelector('dialog[open]'))return;
    target.focus({preventScroll:true});
    requestAnimationFrame(()=>{
      // Some mobile browsers clear focus after the popstate handler.
      if(target.isConnected&&target.getClientRects().length&&!dlg.open&&
         !document.querySelector('dialog[open]')&&document.activeElement===document.body)
        target.focus({preventScroll:true});
    });
  }
  function closeCare(traverse=true,restore=true){
    if(dlg.open)dlg.close();
    if(restore)restoreOrigin();
    if(traverse&&ownsCare()&&!returning){
      returning=true;
      history.back();
    }
  }
  function openCare(origin,push=true){
    if(!root.isConnected||dlg.open||returning||(busy&&!ownsCare()))return;
    if(!origin.getClientRects().length&&push)return;
    careOrigin=origin;
    invite.hidden=!model||room.hidden||!room.clientWidth;
    select(0);
    showChalet(true);
    dlg.showModal();
    if(push&&!ownsCare()){
      try{history.pushState({...history.state,orysaCompanionCare:{
        id:careId,url:location.href,opener:origin===room?'floor':'shortcut'}},'',location.href);}
      catch{} // Closing remains usable if history storage is unavailable.
    }
    dlg.scrollTop=0;
    run(visit);
  }
  function syncCare(){
    const wasReturning=returning;
    returning=false;
    if(!root.isConnected)return;
    if(ownsCare())openCare(history.state.orysaCompanionCare.opener==='floor'?room:launch,false);
    else if(careOrigin&&(dlg.open||wasReturning))closeCare(false);
  }
  root.showGameAwards=()=>{
    if(busy||dlg.open||returning)return;
    careOrigin=null;
    select(3);dlg.showModal();dlg.scrollTop=0;
    run(refresh);
  };
  root.dispatchEvent(new Event('journey-ready'));
  launch.onclick=()=>openCare(launch);
  window.addEventListener('popstate',syncCare);
  window.addEventListener('pageshow',syncCare);
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden){
      active?.rollback?.();active=null;resetTouch();sound.close();
      if(!ball.hidden){cancelAnimationFrame(frame);frame=0;toss();}
    }
    if(!document.hidden&&!busy&&!endGame&&!home.classList.contains('tossing')&&(dlg.open||data.pet.rest))run(visit);
    else scheduleWake();
  });
  dlg.addEventListener('close',()=>{
    if(dlg.open)return;
    showChalet(false);
    active?.rollback?.();active=null;resetTouch();sound.close();
    clearMoment();
    resetWardrobe();
    endGame?.();
    endGame=null;
    if(home.classList.contains('tossing')){stopGame();draw();}
    if(zoom.getAttribute('aria-pressed')==='true')inspect(false);
  });
  window.addEventListener('hashchange',()=>{
    if(location.hash!=='#world-room'&&dlg.open&&!ownsCare())closeCare(false,false);
    if(!ownsCare())clearCare();
  });
  select(0);
  draw();
  scheduleWake();
  // Consume the owner-only shortcut once, including after a soft navigation.
  const entry=new URL(location.href);
  if(entry.hash==='#world-room'&&entry.searchParams.get('pet')==='miso'){
    entry.searchParams.delete('pet');
    history.replaceState(history.state,'',entry);
    launch.click();
  }else syncCare();
}

// All pet sounds are short envelopes created after a deliberate user gesture.
// Closing care releases the context, including on phones with a context cap.
function careSound(node,field,t){
  let audio;
  const button=node('button','miso-audio',field);
  const Audio=window.AudioContext||window.webkitAudioContext;
  button.hidden=!Audio;
  button.setAttribute('aria-label',t('Звуки догляду','Care sounds'));
  function icon(){
    button.setAttribute('aria-pressed',String(!!audio));
    button.innerHTML='<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="M3 9h4l5-5v16l-5-5H3zM'+(audio?'16 9q3 3 0 6m3-10q7 7 0 14':'16 9l6 6m0-6-6 6')+'"/></svg>';
  }
  function close(){
    audio?.close().catch(()=>{});
    audio=null;
    icon();
  }
  function note(from,to,duration=.16,offset=0,amplitude=.05){
    if(audio?.state!=='running')return;
    const start=audio.currentTime+offset;
    const voice=audio.createOscillator(),level=audio.createGain();
    voice.frequency.setValueAtTime(from,start);
    voice.frequency.exponentialRampToValueAtTime(to,start+duration);
    level.gain.setValueAtTime(0,start);
    level.gain.linearRampToValueAtTime(amplitude,start+.009);
    level.gain.exponentialRampToValueAtTime(.0001,start+duration);
    voice.connect(level).connect(audio.destination);
    voice.start(start);voice.stop(start+duration+.01);
  }
  let lastPurr=-1;
  function purr(){
    if(!audio||audio.currentTime-lastPurr<.84)return;
    lastPurr=audio.currentTime;
    for(let i=0;i<18;i++)note(148+i,84,.066,i*.044,.08*Math.sin((i+1)*Math.PI/19));
  }
  button.onclick=async()=>{
    if(audio)return close();
    try{
      audio=new Audio();
      await audio.resume();
      lastPurr=-1;
      icon();purr();
    }catch{close();}
  };
  icon();
  return {purr,note,close};
}
