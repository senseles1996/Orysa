async ()=>{
 const doc=document,duo=doc.querySelector('#duo'),film=duo.querySelector('#film'),fm=duo.querySelector('#fm');
 const icons={
 full:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 small:'M9 3v6H3m12-6v6h6m0 6h-6v6m-6 0v-6H3',
 cinema:'M3 5h18v14H3z M3 9h18M3 15h18',
 pop:'M21 10V4H3v16h6 M11 12h11v8H11z',
 pause:'M9 5v14M15 5v14',
 close:'M6 6l12 12M6 18L18 6',
 back:'M15 4l-8 8 8 8',
 left:'M11 6L3 12l8 6zM21 6l-8 6 8 6z',
 right:'M3 6l8 6-8 6zM13 6l8 6-8 6z',
 down:'M5 9l7 7 7-7',
 chat:'M4 4h16v12h-9l-6 4v-4H4z',
 heart:'M12 21L3 12C-2 4 8 0 12 7C16 0 26 4 21 12Z'
 };
 const ico=k=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'+(k==='pause'?3.7:2)+'" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[k]+'"/></svg>';
 const key=k=>'<button class="vk '+k+'">'+ico(k)+'</button>';
 const sheet=new CSSStyleSheet();
 sheet.replaceSync(`
 #duo #film .scene,#screen5 .scene {background-image:url(/static/miso-journey.webp);background-size:205% auto;background-position:left bottom}
 #duo:not(.wide) #film .scene {background-size:255% auto;background-position:6% 98%}
 #duo #film button.vk,#screen5 .vk{position:static;display:grid;place-items:center;min-width:0;min-height:0;width:31px;height:31px;border:0;padding:0;color:#fff;background:#111126a6;border-radius:50%;backdrop-filter:blur(9px);box-shadow:none}
 #duo #film .vk svg,#screen5 .vk svg{height:17px;width:17px}
 #duo:not(.wide) #film .vk.full{position:absolute;right:6px;top:6px;background:#b7a2ff24;color:#eee5ff}
 #duo #film .toolbar{display:flex;position:absolute;top:6px;right:6px;gap:5px}
 #duo.wide #film:after {background:linear-gradient(90deg,#edb1ff 43%,#ffffff75 43%)}
 #duo.wide #film .scene:after{background:linear-gradient(transparent 45%,#070417cf)}
 #duo.wide #film .bottom5 {display:flex;align-items:center;position:absolute;left:7px;bottom:9px;gap:6px;font:600 11px system-ui}
 #duo #film .bottom5 .vk{background:transparent;width:24px}
 #duo.wide #fm .wave{order:1}
 #duo.wide #fm .tune5 {order:2;display:flex;align-items:center;gap:9px}
 #duo.wide #fm .tune5 .vk:not(.pause){background:none;box-shadow:none;color:white;width:21px}
 #duo.wide #fm .tune5 .vk:not(.pause) svg{width:14px;height:14px}
 body.direct-chat .conversation-head #duo.cinema{display:grid;grid-template-columns:1fr;gap:6px}
 #duo.cinema #film{height:208px;width:100%}
 #duo.cinema #fm,#duo.popmode #fm {height:36px;flex-direction:row;justify-content:flex-start;gap:9px;padding:0 7px 0 12px}
 #duo.cinema #fm .wave,#duo.popmode #fm .wave {order:0;margin:0;transform:scale(.81);transform-origin:left}
 #duo.cinema #fm .wave i:nth-child(n+6){display:none}
 #duo.cinema #fm small,#duo.popmode #fm small{display:inline;font-size:11px;margin-left:8px}
 #duo.cinema #fm b,#duo.popmode #fm b{display:inline}
 #duo.cinema #fm button,#duo.popmode #fm button{margin:0 0 0 auto;width:26px;height:26px}
 #duo.popmode #film,#duo.popmode #slide{display:none}
 body.direct-chat .conversation-head #duo.popmode{padding-bottom:7px}
 #screen5{position:fixed;inset:0;isolation:isolate;z-index:999999;color:white;overflow:hidden;font:500 14px system-ui;background:#110e21}
 #screen5 .scene{position:absolute;inset:0;background-size:auto 205%;background-position:15% bottom;z-index:-2}
 #screen5:before{content:"";position:absolute;inset:0;background:linear-gradient(#07051bbc,transparent 28%,transparent 50%,#09041bec);z-index:-1}
 #screen5 .top5,#screen5 .foot5{display:flex;align-items:center;gap:8px;padding:16px 12px}
 #screen5 .live5{margin-left:auto;display:flex;gap:7px;align-items:center;border:1px solid #ee91ff;background:#20122ead;box-shadow:0 0 12px #b249ec55;border-radius:24px;padding:4px 5px 4px 10px;font:600 11px system-ui}
 #screen5 .live5 .vk{width:24px;height:24px;background:linear-gradient(110deg,#b096ff,#ffb0ce);color:#201429}
 #screen5 .live5 .vk svg{width:13px;height:13px}
 #screen5 .eq5{display:flex;align-items:center;gap:2px}
 #screen5 .eq5 i{display:block;background:#ebb1ff;width:2px;border-radius:4px}
 #screen5 .foot5{position:absolute;bottom:0;left:0;right:0;padding-bottom:20px;gap:9px}
 #screen5 .foot5 .vk{background:none}
 #screen5 .progress5{position:relative;flex:1;height:3px;background:linear-gradient(90deg,#e8a3ff 43%,#ffffff65 43%);border-radius:8px}
 #screen5 .progress5:after{content:"";position:absolute;top:-4px;left:42%;background:#fff;width:11px;height:11px;border-radius:50%}
 #screen5 .msgs5{position:absolute;bottom:83px;left:16px;right:16px;display:grid;gap:8px}
 #screen5 .msgs5 div{background:#19142c85;border:1px solid #fff2;backdrop-filter:blur(14px);padding:9px 13px;border-radius:18px 18px 18px 4px;width:fit-content}
 #screen5 .msgs5 div+div{justify-self:end;background:#833fbd85;border-radius:18px 18px 4px 18px}
 #screen5.pip5{inset:auto 10px 144px auto;width:166px;height:96px;border-radius:16px;border:1px solid #dbb6ff95;box-shadow:0 6px 20px #06021588}
 #screen5.pip5 .scene{background-size:205% auto;background-position:left bottom}
 #screen5.pip5 .top5{padding:5px;justify-content:space-between}
 #screen5.pip5 .foot5{padding:3px 7px;font-size:11px;gap:5px}
 #screen5.pip5 .vk{width:26px;height:26px}
 #screen5.pip5 .vk svg{width:14px;height:14px}
 `);
 doc.adoptedStyleSheets=[...doc.adoptedStyleSheets,sheet];
 const tune=Array.from(fm.children,c=>c.cloneNode(true)),base=film.innerHTML;
 const photo=new Image();photo.src='/static/miso-journey.webp';await photo.decode();
 window.mode=m=>{
   doc.querySelector('#screen5')?.remove();
   duo.prepend(fm);
   fm.replaceChildren(...tune.map(c=>c.cloneNode(true)));
   duo.className='';
   film.innerHTML=base;
   film.querySelector('button').remove();
   film.insertAdjacentHTML('beforeend',key('full'));
   if(m==='Mini')return;
   if(m==='Wide'||m==='Cinema'){
     duo.className=m==='Wide'?'wide':'wide cinema';
     duo.style.setProperty('--high','122px');duo.style.setProperty('--ratio','1.5');
     if(m==='Wide'){
       fm.querySelector('button').remove();
       fm.insertAdjacentHTML('beforeend','<div class="tune5">'+key('left')+key('pause')+key('right')+'</div>');
     }
     film.innerHTML='<div class="scene"></div><div class="toolbar">'+key('pop')+key(m==='Cinema'?'down':'cinema')+key('full')+'</div><div class="bottom5">'+key('pause')+'01:12 / 02:48</div>';
     return;
   }
   duo.className='popmode';
   const screen=doc.createElement('section');screen.id='screen5';
   const eq='<span class="eq5">'+[5,10,17,11,7].map(h=>'<i style="height:'+h+'px"></i>').join('')+'</span>';
   if(m==='Full'){
     screen.innerHTML='<div class="scene"></div><div class="top5">'+key('back')+'<strong>З Мартою</strong><div class="live5">'+eq+'Midnight Radio'+key('pause')+'</div>'+key('pop')+'</div><div class="msgs5"><div>Марта · Бачиш світлячків? ✨</div><div>Так, як у казці 💜</div></div><div class="foot5">'+key('pause')+'<small>01:12</small><div class="progress5"></div><small>02:48</small>'+key('chat')+key('small')+'</div>';
   }else{
     screen.className='pip5';
     screen.innerHTML='<div class="scene"></div><div class="top5">'+key('close')+key('full')+'</div><div class="foot5">'+key('pause')+'01:12<div class="progress5"></div></div>';
   }
   doc.body.append(screen);
   screen.querySelectorAll('.eq5 i').forEach((el,index)=>el.style.height=[5,10,17,11,7][index]+'px');
 };
}
