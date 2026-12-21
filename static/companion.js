// Miso is a free room companion. No idle timers, streak expiry or local currency.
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
  portrait.setAttribute('aria-label',t('Погладити Місо. Стрілки обертають модель','Pet Miso. Arrow keys rotate the model'));
  const nap=node('button','miso-nap',field);
  nap.hidden=true;
  const tip=node('small','miso-tip',home,t('Мейн-кун','Maine Coon'));
  let model;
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
  const coats=[t('Мейн-кун','Maine Coon'),t('Рудий','Ginger'),t('Срібло','Silver'),'Aurora'];
  const coatKey='orysa:coat:miso:v1:'+root.dataset.scan;
  let chosen=0;
  try {
    const index=Number(localStorage.getItem(coatKey));
    if(root.dataset.scan&&[1,2].includes(index))chosen=index;
  }catch{}
  const swatches=coats.map((name,i)=>{
    const btn=node('button','miso-coat',looks);
    btn.title=name;
    btn.setAttribute('aria-label',name);
    btn.onclick=()=>changeCoat(i,true);
    return btn;
  });
  const caption=node('span','miso-caption',looks);
  function changeCoat(index,save=false) {
    chosen=index;
    swatches.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===index)));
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
  feed.onclick=()=>claim('feed');
  const ball=node('button','miso-ball',field);
  let throws=0;
  function stopGame() {
    invite.disabled=false;
    ball.hidden=true;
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
    invite.disabled=true;
    ball.hidden=false;
    toss();
    ball.focus({preventScroll:true});
  };
  ball.onclick=()=>{
    if(busy)return;
    if(++throws===3) {
      stopGame();
      if(data.played){
        draw();
        msg.textContent=t('Місо зловив м’ячик!','Miso caught the ball!');
      }else claim('play');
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
    if(!ball.hidden){stopGame();draw();}
    panes.forEach(({tab,panel},i)=>{
      tab.setAttribute('aria-pressed',String(active===i));
      panel.hidden=active!==i;
    });
    model?.refresh();
    msg.textContent='';
    note.textContent=active===2?t('Тестові OC · без реальних оплат','Test OC · no real payments'):
      t('Новий день о 00:00 UTC · без втрати прогресу','Resets at 00:00 UTC · no streak required');
  }
  function draw() {
    const {fed,played,care,spin,days,cases,until,decor,placed}=data;
    const available=decor.filter(d=>!d[4]).length;
    balance.textContent=data.balance+' OC';
    mood.textContent=fed&&played?t('Місо муркоче','Miso is purring'):t('Привіт, я Місо','Hi, I’m Miso');
    if(!ball.hidden)toss();
    feed.disabled=fed;
    const next=[3,7,14,30].find(n=>n>days);
    const rank=days>=30?t('Нерозлучні','Inseparable'):days>=14?t('Найкращі друзі','Best friends'):
      days>=7?t('Друзі','Friends'):days>=3?t('Довіра','Trust'):t('Знайомство','Getting closer');
    affection.textContent=rank+' · '+days+(next?' / '+next:'')+t(' дн.',' days');
    meter.max=next||30;
    meter.value=days;
    play.disabled=false;
    feed.textContent=fed?t('Ситий ✓','Fed ✓'):t('Годувати','Feed')+' +'+care+' OC';
    play.textContent=played?t('Ще раз','Play again'):t('Грати','Play')+' +'+care+' OC';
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
    root.dispatchEvent(new CustomEvent('world-daily',{detail:data}));
    draw();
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
      const result=await postJson('/world/daily',{action,value,day:data.day,opened:data.opened});
      const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
      if(action==='spin'&&result.earned&&animate&&wheel.animate) {
        const end=1080-90*result.sectors.indexOf(result.spin);
        await wheel.animate([{transform:'rotate(0deg)'},{transform:'rotate('+end+'deg)'}],
          {duration:1250,easing:'cubic-bezier(.2,.7,.15,1)'}).finished.catch(()=>{});
      }
      accept(result);
      if(result.expired)msg.textContent=t('Почався новий день. Обери дію ще раз.','A new day started. Try again.');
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
    run(refresh);
  };
  dlg.addEventListener('close',()=>{if(!ball.hidden){stopGame();draw();}});
  window.addEventListener('hashchange',()=>{if(location.hash!=='#world-room'&&dlg.open)dlg.close();});
  select(0);
  draw();
}
