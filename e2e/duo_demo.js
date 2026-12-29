() => {
 const css=new CSSStyleSheet();
 css.replaceSync(`
 body.direct-chat main#main .conversation-head,body.direct-chat main#main .message-form::before {
  background:linear-gradient(110deg,rgba(34,25,64,.64),rgba(18,17,42,.55))!important;
  backdrop-filter:blur(21px) saturate(150%);-webkit-backdrop-filter:blur(21px) saturate(150%);
 }
 body.direct-chat main#main .message-form::before{content:"";position:absolute;inset:-8px -8px;z-index:-1;border-radius:0;box-shadow:inset 0 1px #decaff24}
 body.direct-chat main#main .message-form{background:transparent!important;isolation:auto!important;backdrop-filter:none!important;filter:none!important}
 body.direct-chat main#main .message-form::before{background:linear-gradient(100deg,#261936ba,#17142bc7 60%,#321e47ba)!important;backdrop-filter:blur(24px) saturate(165%)!important;-webkit-backdrop-filter:blur(24px) saturate(165%)!important}
 body.direct-chat main#main .message-form .chat-write{backdrop-filter:blur(20px)}
 body.direct-chat main#main .conversation-head .chat-presence {font-size:0!important}
 body.direct-chat main#main .conversation-head .chat-presence:after{content:"онлайн";font-size:13px;color:#e5def5}
 body.direct-chat main#main .conversation-head .chat-presence:before{width:7px;height:7px}
 body.direct-chat main#main .message-form .chat-write {background:#e6dfff0e!important;box-shadow:inset 0 0 0 1px #dfceff46!important}
 body.direct-chat main#main .conversation-head{padding-bottom:0!important;gap:1px!important}
 body.direct-chat main#main .conversation-head .radio-mini,body.direct-chat .unread-top,body.direct-chat .chat-jump {display:none!important}
 body.direct-chat main#main .conversation-head .chat-radio {
  color:#f5d3ff!important;background:linear-gradient(135deg,#4b2679,#291332)!important;
  box-shadow:inset 0 0 0 1.5px #d487ff,0 0 11px #be47fa88,inset 0 0 9px #f275ff55!important;
  margin-right:3px}
 .chat-radio svg{filter:drop-shadow(0 0 3px #ed81ff)}
 body.direct-chat .conversation-head #duo{display:flex;position:relative;flex:0 0 100%;padding:6px 4px 16px;gap:9px;order:99;
 color:white;touch-action:none;user-select:none;box-sizing:border-box;min-width:0;direction:ltr}
 #duo>article {position:relative;box-sizing:border-box;min-width:0;margin:0;padding:0;overflow:hidden;border-radius:16px;height:var(--high);
 transition:height .25s,transform .2s;cursor:grab;-webkit-touch-callout:none}
 #duo #fm {flex:1 1 0;display:flex;align-items:center;justify-content:space-between;
 background:radial-gradient(ellipse at 90% 100%,#77295166,transparent 65%),linear-gradient(115deg,#291741,#120e25);
 box-shadow:0 0 10px #b041ff57,inset 0 0 12px #cf57ff26}
 #fm:before {position:absolute;inset:0;border-radius:inherit;content:'';padding:1.4px;background:linear-gradient(108deg,#9982ff,#e490ff,#ff92b5);
 mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);mask-composite:exclude;pointer-events:none}
 #duo #film {flex:var(--ratio) 1 0;display:flex;align-items:center;background:#211e3a;box-shadow:inset 0 0 0 1px #cbb0ff40}
 #film .scene {position:absolute;inset:4px auto 4px 4px;width:49px;background:url(/static/riviera.webp) center 33%/cover;border-radius:12px;transition:all .25s}
 #film .scene:after{content:"";position:absolute;inset:0;background:linear-gradient(transparent 40%,#080820ab)}
 #duo b,#duo small{display:block;font-family:system-ui;white-space:nowrap;color:white}
 #duo b {font-size:12px;font-weight:650}
 #duo small{color:#cfbfeb;font-size:10.5px;margin-top:1px;font-variant-numeric:tabular-nums}
 #film>span{margin-left:60px;z-index:1}
 #duo button{display:grid;place-items:center;color:white;background:transparent;padding:0;border:0;min-width:0;min-height:0;box-shadow:none;margin:0;touch-action:none}
 #film button {position:absolute;right:8px;bottom:10px;width:24px;height:24px}
 #fm button {margin-right:8px;background:linear-gradient(125deg,#b798ff,#ffaccd);color:#211327;border-radius:50%;width:29px;height:29px;box-shadow:0 0 11px #ff83d866}
 #duo svg {display:block;width:17px;height:17px}
 #fm .wave{display:flex;gap:2px;align-items:center;margin-left:10px;filter:drop-shadow(0 0 4px #cf6eff)}
 #fm i {width:2.5px;border-radius:8px;background:linear-gradient(#ffb0de,#a483ff)}
 #fm i:nth-child(n+6){display:none}
 #duo #slide {position:absolute;bottom:0;left:50%;transform:translateX(-50%);width:96px;height:16px;cursor:ns-resize}
 #slide:before{content:"";width:40px;height:3px;border-radius:5px;background:#cabbe7aa}
 #duo.wide #film .scene {inset:0;width:100%;border-radius:0}
 #duo.wide #film>span {margin:0;position:absolute;bottom:10px;left:10px}
 #duo.wide #film small {color:white}
 #duo.wide #film button {background:#101125a3;right:8px;bottom:10px;border-radius:50%;width:30px;height:30px}
 #duo.wide #film:after {content:"";position:absolute;bottom:4px;left:9px;right:9px;background:linear-gradient(90deg,#e8a1ff 31%,#ffffff55 31%);height:2px}
 #duo.wide #fm {flex-direction:column;justify-content:space-evenly;text-align:center}
 #duo.wide #fm .wave{margin:0;order:1;gap:2.8px}
 #duo.wide #fm i{display:block;width:2px}
 #duo.wide #fm small{display:none}
 #duo.wide #fm button{order:2;margin:0;width:29px;height:29px}
 #duo.dragging>article,#duo.dragging .scene{transition:none}
 #duo .held{z-index:4;transform:translate(var(--x),6px) scale(.94) rotate(-3deg);filter:drop-shadow(0 4px 9px #d16aff99)}
 #duo .held+article,#duo article:has(+.held){opacity:.65}
 `);
 document.adoptedStyleSheets=[...document.adoptedStyleSheets,css];
 const head=document.querySelector('.conversation-head');
 const duo=document.createElement('section');
 duo.id='duo';
 duo.innerHTML=`<article id="film"><div class="scene"></div><span><b>Відео разом</b><small>01:12 / 02:48</small></span><button><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M3 9h4l5-4v14l-5-4H3Z M16 9l6 6m-6 0l6-6"/></svg></button></article>
 <article id="fm"><div class="wave"></div><span><b>Midnight Radio</b><small>Прямий ефір</small></span><button><svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16" rx="2"/><rect x="14" y="4" width="4" height="16" rx="2"/></svg></button></article><button id="slide"></button>`;
 head.append(duo);
 const wave=duo.querySelector('.wave');
 for(const height of [7,15,24,16,9,13,20,14,10,17,23,13,8,16,11,6,13,17,7]){let i=document.createElement('i');i.style.height=height+'px';wave.append(i)}
 const status=head.querySelector('.chat-presence');
 if(status)status.textContent='онлайн';
 let p=0,drag;
 function draw(n){
  p=Math.max(0,Math.min(n,1));
  duo.style.setProperty('--high',(44+p*78)+'px');
  duo.style.setProperty('--ratio',1+p*.5);
  duo.classList.toggle('wide',p>.24);
 }
 draw(0);
 duo.onpointerdown=e=>{
   const item=e.target.closest('article');
   drag={x:e.clientX,y:e.clientY,p,item,dx:0};
   duo.setPointerCapture(e.pointerId);
   if(item)drag.timer=setTimeout(()=>{drag.swap=true;item.classList.add('held')},330);
 };
 duo.onpointermove=e=>{
   if(!drag)return;
   drag.dx=e.clientX-drag.x;
   const dy=e.clientY-drag.y;
   duo.classList.add('dragging');
   if(drag.swap)duo.style.setProperty('--x',drag.dx+'px');
   else if(Math.abs(dy)>4){clearTimeout(drag.timer);draw(drag.p+dy/78)}
 };
 duo.onpointercancel=duo.onpointerup=e=>{
   if(!drag)return;
   clearTimeout(drag.timer);
   duo.classList.remove('dragging');
   drag.item?.classList.remove('held');
   if(e.type==='pointerup' && drag.swap && (drag.item===duo.firstElementChild?drag.dx:-drag.dx)>85)duo.prepend(duo.children[1]);
   draw(e.type==='pointercancel'?drag.p:Math.round(p));
   drag=null;
 };
 document.querySelector('.bubble').lastElementChild?.blur();
 window.scrollTo(0,0);
 const log=document.querySelector('.conversation');
 log.style.maskImage='linear-gradient(black 0,black calc(100% - 68px),transparent calc(100% - 20px))';
 
}
