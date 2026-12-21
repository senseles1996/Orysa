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
  const head=node('header','',dlg);
  const balance=node('strong','',head);
  const close=node('button','miso-x',head,'×');
  close.setAttribute('aria-label',t('Закрити','Close'));
  close.onclick=()=>dlg.close();
  const tabs=node('div','miso-tabs',dlg);
  const panes=[t('Місо','Miso'),t('Колесо','Wheel'),t('Декор','Decor')].map((label,i)=>{
    const tab=node('button','',tabs,label);
    const panel=node('section','miso-pane',dlg);
    tab.onclick=()=>{if(!busy)select(i);};
    return {tab,panel};
  });
  const [home,spin,shop]=panes.map(p=>p.panel);
  const msg=node('p','miso-msg',dlg);
  msg.setAttribute('role','status');
  const note=node('small','miso-note',dlg);
  const field=node('div','miso-field',home);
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
  const looks=node('div','miso-looks',home);
  looks.setAttribute('role','group');
  looks.setAttribute('aria-label',t('Масть Місо','Miso’s coat'));
  const coats=[t('Мейн-кун','Maine Coon'),t('Бурштин','Amber'),t('Срібло','Silver'),
    'Aurora',t('Каштан','Chestnut'),t('Опал','Opal')];
  const coatKey='orysa:coat:miso:v1:'+root.dataset.scan;
  let chosen=0;
  try {
    const index=Number(localStorage.getItem(coatKey));
    if(root.dataset.scan&&[1,2,4,5].includes(index))chosen=index;
  }catch{}
  const swatches=[0,1,2,4,5,3].map(i=>{
    const name=coats[i];
    const btn=node('button','miso-coat',looks);
    btn.title=name;
    btn.dataset.coat=String(i);
    btn.setAttribute('aria-label',name);
    btn.onclick=()=>changeCoat(i,true);
    return btn;
  });
  const caption=node('span','miso-caption',looks);
  function changeCoat(index,save=false) {
    chosen=index;
    swatches.forEach(btn=>btn.setAttribute('aria-pressed',String(Number(btn.dataset.coat)===index)));
    field.dataset.coat=String(index);
    caption.textContent=coats[index]+(index===3?t(' · примірка',' · preview'):'');
    model?.coat(index);
    if(save&&index!==3&&root.dataset.scan){
      try{localStorage.setItem(coatKey,String(index));}catch{}
    }
  }
  changeCoat(chosen);

  import(versioned('/static/miso-3d.js')).then(({mountMiso})=>{
    model=mountMiso({room,portrait,dialog:dlg,home,hero,nap,tip,reply,url:versioned,t});
    changeCoat(chosen);
    model.setSleep(!!data.pet.rest);
    invite.hidden=room.hidden||!!hero.querySelector('.pm-set:not([hidden],[data-frame="0"])');
  }).catch(()=>{
    room.hidden=looks.hidden=invite.hidden=true;
    const photo=node('img','',portrait);
    photo.alt=t('Мейн-кун','Maine Coon');
    photo.src=versioned('/static/miso.webp');
  });
  const mood=node('h2','',home);
  const care=node('div','miso-care',home);
  const feed=node('button','miso-feed',care);
  const play=node('button','miso-play',care);
  feed.onclick=()=>claim(data.fed?'snack':'feed');
  const hunt=node('button','miso-hunt',home);
  const intro=node('span','',hunt);
  node('strong','',intro,t('Світлячки','Fireflies'));
  const huntLabel=node('small','',intro);
  const arrow=node('span','miso-arrow',hunt);
  arrow.innerHTML='<svg width="20" height="20" viewBox="0 0 20 20"><path fill="currentColor" d="M5 4Q5 1 8 3L17 9Q19 10 17 11L8 17Q5 19 5 16Z"/></svg>';
  arrow.setAttribute('aria-hidden','true');
  let endHunt,loading=false;
  function leaveHunt(){
    endHunt?.();
    endHunt=null;
    if(dlg.open)hunt.focus({preventScroll:true});
  }
  hunt.onclick=async()=>{
    if(busy||loading||endHunt||data.pet.rest)return;
    loading=true;
    try{
      const {meadow}=await import(versioned('/static/miso-night.js'));
      if(!dlg.open||home.hidden||!puzzle.hidden||!ball.hidden||busy||data.pet.rest)return;
      if(!model)throw Error();
      inspect(false);
      msg.textContent='';
      endHunt=meadow({dialog:dlg,node,model,t,account:root.dataset.scan,
        reward:()=>claim(data.played?'fetch':'play'),exit:leaveHunt});
    }catch{
      dlg.classList.remove('hunting');
      model?.hunt(null);
      dlg.querySelector('.night')?.remove();
      msg.textContent=t('Не вдалося завантажити гру. Спробуй ще раз.','Could not load the game. Try again.');
    }finally{loading=false;}
  };
  const tracks=node('button','miso-tracks',home);
  const puzzle=node('div','miso-puzzle',home);
  const prompt=node('strong','',puzzle);
  prompt.setAttribute('role','status');
  const steps=node('div','miso-steps',puzzle);
  const start=node('button','miso-start',puzzle,t('Сховати й повторити','Hide and repeat'));
  const pads=node('div','miso-pads',puzzle);
  const leave=node('button','miso-leave',puzzle,t('До догляду','Back to care'));
  let answer='';
  function sequence(show){
    steps.replaceChildren();
    [...data.pet.pattern].forEach((n,i)=>{
      const digit=show?n:answer[i];
      const mark=node('span','',steps,digit||'·');
      if(digit)mark.dataset.pad=digit;
    });
  }
  function showTracks(wrong=false){
    answer='';
    pads.hidden=true;
    start.hidden=false;
    prompt.textContent=wrong?t('Спробуй ще раз','Try again'):t('Запам’ятай сліди Місо','Remember Miso’s tracks');
    sequence(true);
    model?.play(true,0);
    start.focus();
  }
  tracks.onclick=()=>{
    if(busy)return;
    inspect(false);
    msg.textContent='';
    home.classList.add('tracking');
    puzzle.hidden=false;
    showTracks();
  };
  start.onclick=()=>{
    if(busy)return;
    start.hidden=true;
    pads.hidden=false;
    prompt.textContent=t('Натисни лапки в тому ж порядку','Tap the paws in the same order');
    sequence(false);
    pads.firstElementChild.focus();
  };
  for(const n of ['1','2','3']){
    const pad=node('button','',pads);
    pad.dataset.pad=n;
    pad.append(launch.firstElementChild.cloneNode(true),n);
    pad.onclick=async()=>{
      if(busy||pads.hidden)return;
      if(n!==data.pet.pattern[answer.length])return showTracks(true);
      answer+=n;
      model?.play(true,Number(n)-2);
      sequence(false);
      if(answer===data.pet.pattern){
        stopGame();
        draw();
        await claim('memory',answer);
        if(dlg.open&&!home.hidden)tracks.focus();
      }
    };
  }
  leave.onclick=()=>{
    stopGame();
    draw();
    tracks.focus();
  };
  home.append(bond,invite,looks);
  field.after(mood);
  care.before(hunt);
  const ball=node('button','miso-ball',field);
  let throws=0;
  function stopGame() {
    home.classList.remove('tracking','tossing');
    puzzle.hidden=ball.hidden=true;
    nap.disabled=false;
    throws=0;
    model?.play(false);
  }
  function toss() {
    const left=[1,0,2][throws];
    model?.play(true,[1,-1,0][throws]);
    ball.style.left=['12%','88%','50%'][left];
    ball.style.top=['72%','59%','82%'][left];
    ball.setAttribute('aria-label',t('М’ячик','Ball')+' '+(throws+1)+'/3');
    mood.textContent=t('Торкнись м’ячика · ','Tap the ball · ')+(throws+1)+'/3';
  }
  play.onclick=()=>{
    if(busy)return;
    inspect(false);
    msg.textContent='';
    home.classList.add('tossing');
    nap.disabled=invite.disabled=feed.disabled=play.disabled=tracks.disabled=true;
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
  const more=node('a','',shop,t('Одяг і речі →','Clothes and items →'));
  more.href='/shop';
  function select(active) {
    if(!ball.hidden||!puzzle.hidden){stopGame();draw();}
    if(zoom.getAttribute('aria-pressed')==='true')inspect(false);
    panes.forEach(({tab,panel},i)=>{
      tab.setAttribute('aria-pressed',String(active===i));
      panel.hidden=active!==i;
    });
    model?.refresh();
    if(active===0)tracks.after(msg);
    else note.before(msg);
    msg.textContent='';
    note.textContent=active===2?t('Тестові OC · без реальних оплат','Test OC · no real payments'):
      t('Новий день о 00:00 UTC · без втрати прогресу','Resets at 00:00 UTC · no streak required');
  }
  function draw() {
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
    nap.textContent=resting?t('Розбудити','Wake up'):t('Спати','Sleep');
    nap.setAttribute('aria-pressed',String(resting));
    model?.setSleep(resting);
    feed.disabled=resting||(fed&&pet.food>=85);
    tracks.textContent=t('Сліди Місо · перемог ','Miso’s tracks · wins ')+pet.wins;
    hunt.disabled=tracks.disabled=invite.disabled=play.disabled=resting;
    huntLabel.textContent=played?t('Лови вогники й бий рекорд','Catch lights and beat your best'):
      t('Спіймай 5 вогників · +','Catch 5 lights · +')+care+' OC';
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
      if(!busy&&!document.hidden)run(refresh);
    },1000*Math.min(dlg.open?60:600,data.pet.rest)+250);
  }
  const refresh=async()=>accept(await postJson('/world/daily',{action:'state'}));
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
  function claim(action,value) {
    return run(async()=>{
      const result=await postJson('/world/daily',{action,value,day:data.day,opened:data.opened,revision:data.pet.revision});
      const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
      if(action==='spin'&&result.earned&&animate&&wheel.animate) {
        const end=1080-90*result.sectors.indexOf(result.spin);
        await wheel.animate([{transform:'rotate(0deg)'},{transform:'rotate('+end+'deg)'}],
          {duration:1250,easing:'cubic-bezier(.2,.7,.15,1)'}).finished.catch(()=>{});
      }
      accept(result);
      if(result.expired)msg.textContent=t('Почався новий день. Обери дію ще раз.','A new day started. Try again.');
      else if(result.stale)msg.textContent=t('Стан Місо оновлено. Спробуй ще раз.','Miso was updated. Try again.');
      else if(action==='memory')msg.textContent=t('Усі сліди знайдено! Перемог · ','All tracks found! Wins · ')+data.pet.wins;
      else if(action==='fetch'&&endHunt&&!result.replay)msg.textContent=t('Місо впіймав світлячків!','Miso caught the fireflies!');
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
      } else if(action==='place')msg.textContent=result.placed?t('Ваза в кімнаті','Vase displayed'):t('Вазу прибрано','Vase removed');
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
  launch.onclick=()=>{
    if(busy)return;
    invite.hidden=!model||room.hidden||!room.clientWidth;
    select(0);
    dlg.showModal();
    dlg.scrollTop=0;
    run(refresh);
  };
  document.addEventListener('visibilitychange',()=>{
    if(!document.hidden&&!busy&&!endHunt&&ball.hidden&&puzzle.hidden&&(dlg.open||data.pet.rest))run(refresh);
  });
  dlg.addEventListener('close',()=>{
    if(endHunt)leaveHunt();
    if(!ball.hidden||!puzzle.hidden){stopGame();draw();}
    if(zoom.getAttribute('aria-pressed')==='true')inspect(false);
  });
  window.addEventListener('hashchange',()=>{if(location.hash!=='#world-room'&&dlg.open)dlg.close();});
  select(0);
  draw();
  scheduleWake();
}
