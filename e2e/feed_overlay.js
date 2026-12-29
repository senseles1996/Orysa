async()=>{
 const q=s=>document.querySelector(s);
 const styles=new CSSStyleSheet();
 styles.replaceSync(`
 #co{position:fixed;inset:0;z-index:20000;pointer-events:none;color:white;font:500 14px/1.3 system-ui;letter-spacing:-.1px}
 #co *{box-sizing:border-box}
 #co svg{width:20px;height:20px;display:block;flex:none}
 #co .f{display:flex;align-items:center;gap:8px}
 #co .glass{background:linear-gradient(115deg,#251639b8,#0d0e23a6);backdrop-filter:blur(19px) saturate(145%);box-shadow:inset 0 0 0 1px #f5eaff42,0 4px 18px #09072035}
 #co .bar{position:absolute;top:62px;left:12px;right:12px;border-radius:24px;padding:5px 6px 5px 10px;gap:6px}
 #co .bar .state{flex:1;display:grid;gap:2px;padding-left:3px}
 #co .state strong{font-size:14px;letter-spacing:.02px}
 #co .state small{font-size:11.5px;color:#e6dafb;font-weight:520}
 #co .logo{width:33px;height:28px;filter:drop-shadow(0 0 6px #d688fb8c)}
 #co .round{display:grid;place-items:center;width:35px;height:35px;border-radius:100%;background:#e3ceff24;flex:none}
 #co .hang{background:#e94367}
 #co .bar .down svg{width:14px;height:14px}
 #co .square{position:absolute;right:13px;top:128px;width:103px;height:137px;box-shadow:0 0 0 1px #e7affcaa,0 4px 18px #05031b75;border-radius:22px;overflow:hidden;background:#17142c}
 #co img{width:100%;height:100%;object-fit:cover;display:block}
 #co .name{position:absolute;bottom:0;inset-inline:0;background:linear-gradient(transparent,#080516e0);padding:25px 8px 9px;justify-content:space-between;font-size:12px;font-weight:650}
 #co .name svg{width:16px;height:16px;color:#9bffd9}
 #co .self{width:46px;height:58px;position:absolute;right:107px;top:180px;border:1.5px solid #e0bffa;border-radius:14px;overflow:hidden;background:#21172b}
 #co .input{position:absolute;bottom:81px;left:12px;right:12px;gap:8px}
 #co .field{flex:1;border-radius:25px;height:44px;padding:0 14px;justify-content:space-between;color:#f6eef9d6;font-size:14px}
 #co .field svg{color:white}
 #co .send{width:42px;height:42px;background:linear-gradient(125deg,#ad92ff,#ffc1d6);color:#260f37}
 #co .thread{position:absolute;bottom:136px;left:13px;right:65px;display:flex;flex-direction:column;gap:6px}
 #co .msg{max-width:97%;padding:8px 12px;border-radius:17px 17px 17px 5px;width:fit-content;font-size:13.5px;overflow-wrap:anywhere}
 #co .msg b{color:#e4c5ff;font-size:12px;margin-right:5px}
 #co .mine{align-self:flex-end;background:linear-gradient(106deg,#6f45cfdf,#a03cadd9);border-radius:17px 17px 5px 17px}
 #co .tiny{font:500 10px system-ui;color:#f5e2ffce;margin-left:6px;white-space:nowrap}
 #co .notice{position:absolute;left:13px;top:129px;font-size:12px;padding:7px 11px;border-radius:19px}
 #co .notice svg{width:16px;height:16px;color:#f8c9fa}
 #co .bigger{width:125px;height:160px}
 #co .side{display:flex;position:absolute;right:13px;top:130px;gap:6px}
 #co .side .square{position:relative;right:auto;top:auto;width:83px;height:106px;border-radius:18px}
 #co .side .active{box-shadow:0 0 0 2px #ebb5fc,0 0 16px #d564e785}
 #co .side .name{padding:22px 6px 7px;font-size:11.5px}
 #co .panel{position:absolute;left:5px;right:5px;bottom:72px;border-radius:25px;padding:8px 10px 65px;background:linear-gradient(145deg,#201834d9,#100f24ed);border:1px solid #edd3ff36;backdrop-filter:blur(19px)}
 #co .panel .thread{position:static}
 #co .panel .pull{width:38px;height:4px;background:#ddd0eb90;border-radius:5px;margin:auto}
 #co .heading{padding:7px 4px 13px;font-weight:650;font-size:15px;justify-content:space-between}
 #co .heading small{font-size:12px;color:#d3c2ea;font-weight:500}
 body.watch-page .slide .slide-info{bottom:240px!important;left:15px!important;right:67px!important;max-height:70px}
 body.watch-page .slide-info .slide-body{font:620 16px/1.25 system-ui;margin:3px 0}
 body.watch-page .slide-info .film-credit{font-size:12px;color:#ffffffd6}
 body.watch-page .slide .slide-rail{bottom:137px!important}
 body.watch-page .slide .watch-play,body.watch-page .slide .watch-progress{display:none!important}
 body.watch-page .slide .watch-sound{top:auto!important;bottom:298px!important}
 body.watch-page .slide .watch-together{color:#efbcff!important}
 body.watch-page .watch-feed{scroll-behavior:auto!important;scroll-snap-type:none!important}
 body.watch-page .slide::after{background:linear-gradient(#08051abd,transparent 26%,transparent 45%,#060419ae 79%,#07071ada)!important}
 body.chatPreview .slide .slide-info{bottom:394px!important}
 body.chatPreview .slide .slide-rail{bottom:389px!important}
 body.chatPreview .slide .watch-sound{bottom:554px!important}
 `);
 document.adoptedStyleSheets=[...document.adoptedStyleSheets,styles];
 const art=document.createElement("div");art.id="co";document.body.append(art);
 const sheet=new CSSStyleSheet();sheet.replaceSync(`
 body.watch-page .slide .watch-fit,body.watch-page .slide .watch-seek,body.watch-page .slide .watch-sound,body.watch-page .mood-open,.watch-page .watch-time,.watch-page .watch-progress,.watch-page .watch-play{display:none!important}
 body.watch-page .slide .slide-info .slide-body{font-size:19px!important;font-weight:700!important}
 #co .square,#co .self{background:radial-gradient(ellipse at 95% 0%,#ffdea4,#8c5755 50%,#4c3651)}
 #co .me{background:linear-gradient(135deg,#a19cb5,#24344b)}
 #co .square img,#co .self img{position:absolute;width:215%!important;max-width:none!important;max-height:none!important;height:auto!important;left:-57.5%;top:-10%;object-fit:contain}
 #co .timeline{position:absolute;bottom:222px;left:14px;right:68px;font-size:11px;font-variant-numeric:tabular-nums;gap:9px;color:#fffd}
 #co .line{height:3px;border-radius:3px;flex:1;background:linear-gradient(90deg,#97deff,#eaaeff 33%,#ffffff59 33%)}
 #co .timeline svg{width:13px;height:13px}
 #co .thumb{position:absolute;left:14px;top:129px;padding:6px 10px 6px 6px;border-radius:21px;font-size:12px}
 #co .thumb .round{width:26px;height:26px}
 #co .thumb svg{width:16px;height:16px;color:#f6d1ff}
 body.chatPreview .slide .slide-info{bottom:405px!important}
 body.chatPreview #co .timeline{bottom:392px}
 body.motionPreview .slide :is(.slide-info,.slide-rail){visibility:hidden}
 #co .now{position:absolute;left:14px;bottom:243px;text-shadow:0 1px 5px #000}
 #co .now b{display:block;font-size:19px;margin-top:3px}
 #co .edge{position:absolute;top:43%;left:50%;transform:translate(-50%,-50%);padding:10px 16px;border-radius:23px;font-size:13px;white-space:nowrap}
 #co .edge svg{color:#f9b9ff}
 #co .hint{font-size:12px;display:grid;line-height:1.4}
 #co .hint span{font-size:10px;color:#e7d4ff}
 #co .msg{line-height:1.32}
 #co .heading svg{color:#dab5ff}
 `);document.adoptedStyleSheets=[...document.adoptedStyleSheets,sheet];
 const paths={mic:'M9 6a3 3 0 1 1 6 0v6a3 3 0 0 1-6 0z M5 11a7 7 0 0 0 14 0M12 18v3M9 21h6',cam:'M5 5h9q2 0 2 2v10q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M16 10l6-4v12l-6-4',hang:'M2 15c0-9 20-9 20 0l-4 2-2-4H8l-2 4z',down:'M6 9l6 6 6-6',wave:'M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4',send:'M3 11L21 3l-8 18-2-8zM11 13L21 3',smile:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M8 14q4 5 8 0M9 9v.6M15 9v.6',heart:'M12 21L4 13C-4 5 7-1 12 6c5-7 16-1 8 7z',pause:'M9 5v14M15 5v14',up:'M5 11l7-7 7 7M12 4v16',turn:'M3 9a9 9 0 0 1 15-3l3 3m-6 0h6V3M21 15a9 9 0 0 1-15 3l-3-3m0 6v-6h6',star:'M12 2l3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z'};
 const icon=k=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>';
 const logo='<svg class="logo" viewBox="0 0 36 28"><defs><linearGradient id="shine"><stop stop-color="#bda6ff"/><stop offset=".6" stop-color="#ffb3df"/><stop offset="1" stop-color="#fff1ba"/></linearGradient></defs><path fill="none" stroke="url(#shine)" stroke-width="3.6" d="M18 14C-3-12-3 40 18 14S39 40 18 14Z"/></svg>';
 const face=n=>'<img src="/static/portrait-'+n+'.webp">';
 const marta='<div class="square"><div>'+face(16)+'</div><div class="f name">Марта '+icon('wave')+'</div></div>';
 const me='<div class="square me">'+face(18)+'<div class="f name">Ви '+icon('mic')+'</div></div>';
 const msg=(text,mine=false,time='')=>'<div class="msg glass '+(mine?'mine':'')+'">'+(mine?'':'<b>Марта</b>')+text+(time?'<span class="tiny">'+time+'</span>':'')+'</div>';
 const wait=n=>new Promise(r=>setTimeout(r,n));
 const feed=q('.watch-feed');
 window.showView=async i=>{
   const n=[0,2,6,0,1][i], slide=feed.querySelectorAll('.slide')[n], video=slide.querySelector('video');
   document.body.classList.toggle('chatPreview',i===4);document.body.classList.toggle('motionPreview',i===3);
   slide.scrollIntoView({behavior:'instant',block:'start'});
   await wait(450);
   const ready=async v=>{
     v.preload='auto';v.muted=true;
     await Promise.race([v.play().catch(()=>{}),wait(2200)]);
     if(v.duration)v.currentTime=v.duration*.33;
     await wait(250);v.pause()
   };
   await ready(video);
   if(i===3){
     const nxt=feed.querySelectorAll('.slide')[2];slide.after(nxt);
     await ready(nxt.querySelector('video'));
     feed.scrollTop=slide.offsetHeight*.545;
     await wait(200)
   }
   const title=['Удвох','Ведучий','По черзі','Удвох','Удвох'][i];
   let header='<div class="bar glass f">'+logo+'<div class="state"><strong>Разом · '+title+'</strong><small>'+['Гортаєте обоє','Ви керуєте стрічкою','Зараз гортає Марта','Ви дивитеся разом','Гортаєте обоє'][i]+'</small></div><div class="down">'+icon('down')+'</div><div class="round">'+icon('mic')+'</div><div class="round">'+icon('cam')+'</div><div class="round hang">'+icon('hang')+'</div></div>';
   let camera=i===2?'<div class="side">'+me+marta.replace('square','square active')+'</div>':i===1?marta.replace("square","square bigger")+'<div class="self me" style="right:128px;top:201px">'+face(18)+'</div>':marta+'<div class="self me">'+face(18)+'</div>';
   let notice=['', '<div class="thumb f glass"><div class="round">'+icon('turn')+'</div>Передати Марті</div>', '<div class="thumb f glass"><div class="round">'+icon('turn')+'</div>Далі ви</div>', '<div class="edge f glass">'+icon('up')+'Марта гортає</div><div class="now">Orysa Studio<b>Ніч над гірським озером</b></div>',''][i];
   let messages=[msg('Це ж наш знак ∞')+msg('Точно! Зберігаю 💜',true),msg('А можна ще раз цей момент?')+msg('Зараз відмотаю',true),msg('Дивись, які кольори!')+msg('Хочу побачити наживо',true),msg('Покажу тобі ще одне')+msg('Давай 💜',true),msg('Ти тут?','', '21:08')+msg('Так, бачу тебе',true,'21:08')+msg('Бачиш відображення у воді?',false,'21:09')+msg('Так, наче два неба 💜',true,'21:09')+msg('Збережемо в «Наше»?',false,'21:09')][i];
   let chat='<div class="thread">'+messages+'</div>';
   if(i===4)chat='<div class="panel"><div class="pull"></div><div class="heading f">Чат із Мартою <small>Лише для вас двох</small>'+icon('down')+'</div>'+chat+'</div>';
   let input='<div class="input f"><div class="field f glass">'+(i===4?'Уже зберігаю':'Написати Марті…')+icon('smile')+'</div><div class="round send">'+icon(i===4?'send':'heart')+'</div></div>';
   const duration=Math.floor((i===3?feed.querySelectorAll(".slide")[1].querySelector("video"):video).duration||9);
   art.innerHTML=header+camera+notice+chat+input+'<div class="timeline f">'+icon('pause')+'<div class="line"></div>0:'+String(duration).padStart(2,'0')+'</div>';
   await Promise.all([...art.querySelectorAll('img')].map(im=>im.decode()))
 }
}
