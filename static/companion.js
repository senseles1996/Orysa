// Miso is a free room companion. No idle timers, streak expiry or local currency.
const kitten=`<svg viewBox="0 0 200 155" aria-hidden="true">
  <defs>
    <radialGradient id="miso-fur" cx=".34" cy=".26" r=".8">
      <stop stop-color="#ffe2b2"/><stop offset=".65" stop-color="#e9a263"/><stop offset="1" stop-color="#ac5939"/>
    </radialGradient>
    <linearGradient id="miso-cream" x2=".25" y2="1">
      <stop stop-color="#fffdf4"/><stop offset="1" stop-color="#ffdfb9"/>
    </linearGradient>
  </defs>
  <ellipse cx="103" cy="141" rx="77" ry="8" fill="#472229" opacity=".15"/>
  <g fill="none" stroke-linecap="round" stroke-width="16" class="miso-tail">
    <path d="M127 133Q182 144 176 107Q174 95 163 100" stroke="#bc6a47"/>
    <path d="M176 108Q174 95 163 100" stroke="#ffe9ca"/>
  </g>
  <path fill="url(#miso-fur)" d="M54 89Q11 154 78 140H123Q174 148 133 85Z"/>
  <path fill="url(#miso-cream)" d="M60 90Q88 105 129 93L111 138H76Z"/>
  <g fill="url(#miso-cream)"><ellipse cx="73" cy="135" rx="18" ry="10"/><ellipse cx="112" cy="135" rx="18" ry="10"/></g>
  <path d="M58 96Q93 113 129 96" fill="none" stroke="#426a61" stroke-width="9"/>
  <circle cx="93" cy="110" r="7" fill="#ffc861" stroke="#b36c30" stroke-width="2"/>
  <g class="miso-head">
    <path fill="url(#miso-fur)" d="M36 58Q23 2 38 6Q55 9 70 25Q94 18 116 25Q156 -12 155 16L150 56C176 123 9 123 36 58"/>
    <path fill="#bc6c56" d="M42 47L37 15Q48 19 61 31ZM127 31Q141 18 148 15L144 47Z"/>
    <path fill="#ac5635" opacity=".6" d="M72 25Q80 51 83 23L91 22Q96 64 99 22L106 23Q108 51 115 25Q94 19 72 25M32 63L52 70L33 71M153 63L135 70L153 71"/>
    <path fill="url(#miso-cream)" d="M42 84Q71 89 92 58Q114 87 145 84C128 110 60 110 42 84"/>
    <g class="miso-eyes" fill="#33242a">
      <ellipse cx="66" cy="62" rx="8" ry="10"/><ellipse cx="120" cy="62" rx="8" ry="10"/>
      <g fill="white"><circle cx="63" cy="58" r="3"/><circle cx="117" cy="58" r="3"/></g>
    </g>
    <path stroke="#583336" fill="none" stroke-width="2.6" stroke-linecap="round" d="M83 79Q87 85 93 77Q98 85 103 79"/>
    <path d="M87 72Q93 68 99 72Q93 82 87 72" fill="#ac5654"/>
    <path d="M57 79L16 75M54 84L21 89M130 79L170 75M132 84L165 89" fill="none" stroke="#76472e" stroke-width="1.2"/>
  </g>
</svg>`;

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
  const cat=node('div','miso-cat',field);
  cat.innerHTML=kitten;
  const mood=node('h2','',home);
  const care=node('div','miso-care',home);
  const feed=node('button','miso-feed',care);
  const play=node('button','miso-play',care);
  feed.onclick=()=>claim('feed');
  const ball=node('button','miso-ball',field);
  let throws=0;
  function stopGame() {
    ball.hidden=true;
    throws=0;
    cat.style.translate='';
  }
  function toss() {
    const left=[1,0,2][throws];
    ball.style.left=['12%','88%','50%'][left];
    ball.style.top=['72%','36%','88%'][left];
    ball.setAttribute('aria-label',t('М’ячик','Ball')+' '+(throws+1)+'/3');
    mood.textContent=t('Торкнись м’ячика · ','Tap the ball · ')+(throws+1)+'/3';
  }
  play.onclick=()=>{
    if(busy)return;
    ball.hidden=false;
    toss();
    ball.focus({preventScroll:true});
  };
  ball.onclick=()=>{
    if(busy)return;
    cat.style.translate=throws?'-13%':'13%';
    if(++throws===3) {
      stopGame();
      claim('play');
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
    play.disabled=played;
    feed.textContent=fed?t('Ситий ✓','Fed ✓'):t('Годувати','Feed')+' +'+care+' OC';
    play.textContent=played?t('Пограли ✓','Played ✓'):t('Грати','Play')+' +'+care+' OC';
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
        if(action!=='spin'&&animate&&cat.animate)cat.animate(
          [{transform:'none'},{transform:action==='play'?'translateY(-14px) rotate(-7deg)':'translateY(5px) scale(.96)'},{transform:'none'}],{duration:460});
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
    select(0);
    dlg.showModal();
    run(refresh);
  };
  window.addEventListener('hashchange',()=>{if(location.hash!=='#world-room'&&dlg.open)dlg.close();});
  select(0);
  draw();
}
