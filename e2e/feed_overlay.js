async()=>{
 const sheet=new CSSStyleSheet();
 sheet.replaceSync(`
 body.watch-page .slide .watch-together,body.watch-page .slide .watch-fit,body.watch-page .slide .watch-play,body.watch-page .mood-open {display:none!important}
 #twin{position:fixed;inset:0;z-index:20000;pointer-events:none}
 #twin *{box-sizing:border-box}
 #twin .camera{position:absolute;border-radius:50%;overflow:hidden;background:linear-gradient(125deg,#505677,#151937);box-shadow:0 0 0 2px #120c29}
 #twin .guest{background:linear-gradient(135deg,#704e5e,#ffcd96)}
 #twin img{position:absolute;max-width:none!important;max-height:none!important;width:188%!important;height:auto!important;left:-44%;top:-11%;object-fit:contain}
 #twin .loop{position:absolute;top:64px;left:calc(50% - 77px);width:154px;height:74px}
 #twin .loop .camera{top:8px;left:8px;width:58px;height:58px}
 #twin .loop .guest{left:88px}
 #twin .loop svg{position:absolute;inset:0;overflow:visible;width:100%;height:100%}
 #twin .loop .ink{filter:drop-shadow(0 0 2px #feceff84) drop-shadow(0 0 7px #bb52feaa)}
 #twin .duet{position:absolute;top:68px;right:16px;width:106px;height:72px}
 #twin .duet .camera{width:51px;height:51px;left:0;top:6px;box-shadow:0 0 0 2px #110e28,0 0 0 3.5px #b693ff,0 0 15px #9c6dffbc}
 #twin .duet .guest{width:64px;height:64px;left:41px;top:0;box-shadow:0 0 0 2px #24142a,0 0 0 3.5px #ffaada,0 0 16px #da60bcab}
 #twin .duet svg,#twin .bridge svg{position:absolute;width:29px;height:21px;left:30px;top:47px;filter:drop-shadow(0 0 4px #ae63ff)}
 #twin .stack{position:absolute;right:12px;bottom:185px;width:52px;height:125px}
 #twin .stack .camera{width:46px;height:46px;top:3px;left:3px;box-shadow:0 0 0 2px #101525,0 0 0 3.5px #7af2f3,0 0 15px #6baffc99}
 #twin .stack .guest{top:75px;box-shadow:0 0 0 2px #18142c,0 0 0 3.5px #d7a2ff,0 0 15px #bd5ffcb8}
 #twin .stack svg{position:absolute;top:52px;left:13px;width:26px;height:20px;filter:drop-shadow(0 0 4px #bd84ff)}
 #twin .bridge{position:absolute;top:69px;left:16px;width:117px;height:48px}
 #twin .bridge .camera{width:42px;height:42px;left:0;top:2px;box-shadow:0 0 0 1.5px #1b1730,0 0 0 2.5px #baa2ff,0 0 9px #a873ffa1}
 #twin .bridge .guest{left:79px;box-shadow:0 0 0 1.5px #1b1730,0 0 0 2.5px #ffbecc,0 0 9px #f58dc9a1}
 #twin .bridge svg{left:47px;top:12px;width:27px}
 #twin .toolbar{position:absolute;top:147px;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:7px;padding:5px;border-radius:36px;background:#14152da6;backdrop-filter:blur(17px);box-shadow:inset 0 0 0 1px #f5ddff42,0 3px 15px #10052347}
 #twin .action{display:grid;place-items:center;border-radius:50%;background:#e3d6ff24;width:38px;height:38px;color:white}
 #twin .action:last-child{background:#e54460}
 #twin .action svg{width:20px;height:20px}
 `);
 document.adoptedStyleSheets=[...document.adoptedStyleSheets,sheet];
 const layer=document.createElement('div');layer.id='twin';document.body.append(layer);
 const slide=document.querySelector('#slide-orysa-northern-lights');
 slide.scrollIntoView({behavior:'instant',block:'start'});
 const v=slide.querySelector('video');
 await new Promise(r=>setTimeout(r,550));
 await v.play();v.currentTime=v.duration*.33;
 await new Promise(r=>setTimeout(r,200));v.pause();
 const pair='<div class="camera"><img src="/static/portrait-18.webp"></div><div class="camera guest"><img src="/static/portrait-16.webp"></div>';
 const grad='<defs><linearGradient id="silk"><stop stop-color="#8c9dff"/><stop offset=".34" stop-color="#d6a5ff"/><stop offset=".52" stop-color="#fff2fe"/><stop offset=".77" stop-color="#ff96d5"/><stop offset="1" stop-color="#ffcbac"/></linearGradient></defs>';
 const path='M77 37 L62 17 A32 32 0 1 0 62 57 L92 17 A32 32 0 1 1 92 57 Z';
 const infinity='<svg viewBox="0 0 154 74">'+grad+'<path d="'+path+'" stroke="#190f29" stroke-width="5" fill="none"/><path class="ink" d="'+path+'" fill="none" stroke="url(#silk)" stroke-width="3"/><path d="M69 47.67L85 26.33" stroke="#251432" stroke-width="5.7"/><path stroke-linecap="round" d="M68 49L86 25" stroke="#ffe4ff" stroke-width="3"/></svg>';
 const mark='<svg viewBox="0 0 36 28">'+grad+'<path d="M18 14C-3-12-3 40 18 14S39 40 18 14Z" stroke="#1a0d2d" stroke-width="7" fill="none"/><path d="M18 14C-3-12-3 40 18 14S39 40 18 14Z" stroke="url(#silk)" stroke-width="3.9" fill="none"/></svg>';
 const css=new CSSStyleSheet();
 css.replaceSync(`
 body.watch-page .slide .slide-rail,body.watch-page .slide .watch-sound,body.watch-page .slide .slide-info {display:none!important}
 #twin{color:#fff;font:500 14px/1.28 system-ui}
 #twin .room{width:max-content;position:absolute;top:68px;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:9px}
 #twin .room svg{width:31px;height:29px;filter:drop-shadow(0 0 4px #b461ff)}
 #twin .room .camera,#twin .count{position:relative;flex:none;width:50px;height:50px;border:1.6px solid #d5aaff;background:linear-gradient(145deg,#e7ac9b,#7f4668);box-shadow:0 0 0 2px #120c29,0 0 10px #bb85ff7d}
 #twin .room .camera:nth-child(odd){background:linear-gradient(145deg,#99c3db,#4a437f);border-color:#a9baff}
 #twin .room .speaker{border:2px solid #7fffdf!important;box-shadow:0 0 0 2px #0a2936,0 0 12px #3efae1c2!important}
 #twin .room .camera img{top:-8%;width:198%!important;left:-49%}
 #twin .room.r0{left:auto;right:16px;transform:none;gap:0}
 #twin .room.r0 .camera{margin-left:-6px}
 #twin .room.r0 svg{margin-right:12px}
 #twin .room.r2 .camera{width:43px;height:43px}
 #twin .room.r3{gap:0;left:16px;transform:none;padding:5px 7px 5px 9px;border-radius:32px;background:#1110279c;backdrop-filter:blur(14px);box-shadow:inset 0 0 0 1px #e4deff2e}
 #twin .room.r3 .camera,#twin .count{width:43px;height:43px;margin-left:-7px}
 #twin .room.r3 svg{margin-right:15px;width:27px}
 #twin .count{background:#392751;display:grid;place-items:center;border-radius:50%;font-weight:650}
 #twin .rail{position:absolute;right:7px;bottom:137px;width:53px;display:grid;gap:17px;justify-items:center;text-align:center;text-shadow:0 1px 5px #000;letter-spacing:-.25px;font-size:12px;font-weight:650}
 #twin .rail svg{display:block;width:31px;height:31px;margin:0 auto 3px;filter:drop-shadow(0 1.5px 3px #05091973)}
 #twin .rail svg.organ{width:39px;height:41px;margin-bottom:1px}
 #twin .author{position:relative;width:45px;height:45px;border-radius:50%;display:grid;place-items:center;background:radial-gradient(ellipse at 80% 5%,#704882,#252043 65%);border:1.6px solid white;margin-bottom:9px}
 #twin .author:after{position:absolute;content:"+";background:#d94f89;bottom:-10px;border-radius:50%;width:20px;height:20px;line-height:18px;font-size:20px;font-weight:500;text-shadow:none}
 #twin .author svg{margin:0}
 #twin .meta{position:absolute;left:15px;bottom:122px;text-shadow:0 1px 6px #02021cab}
 #twin .meta strong{display:block;font-size:17px;margin-bottom:6px}
 #twin .meta div{margin:4px 0;font-size:15px}
 #twin .meta small{display:flex;align-items:center;gap:6px;font-size:13px;color:#f5ecff}
 #twin .meta svg{width:16px;height:16px}
 #twin .big{position:absolute;inset:0;background:radial-gradient(ellipse at 100% 30%,#32213b,transparent 52%),radial-gradient(ellipse at 0% 40%,#1e2145,transparent 57%),#0c0919;display:flex;flex-direction:column;justify-content:center;align-items:center}
 #twin .big>svg{width:48px;margin-bottom:15px}
 #twin .big h1{font:630 26px system-ui;letter-spacing:-1px;margin:0 0 42px;color:white}
 #twin .detail{display:flex;width:100%;justify-content:space-evenly}
 #twin .detail section{display:grid;justify-items:center;gap:20px;font-size:14px}
 #twin .detail .organ{width:145px;height:165px}
 #twin .detail small{display:grid;gap:3px;justify-items:center;font-size:12px}
 #twin .detail small .organ{width:39px;height:41px}
 #twin .detail hr{height:1px;width:92px;background:#fff3;border:0}
 #twin .lit{filter:drop-shadow(0 1px 7px #ff246a77)!important}
 `);
 document.adoptedStyleSheets=[...document.adoptedStyleSheets,css];
 const heart=(on,id)=>`<svg class="organ ${on?'lit':''}" viewBox="0 0 100 112">
 <defs>
 <linearGradient id="h${id}" x1=".2" y1="0" x2=".85" y2=".95">
 <stop stop-color="${on?'#ffb1bd':'#fff'}"/><stop offset=".39" stop-color="${on?'#ff5771':'#fff'}"/><stop offset=".77" stop-color="${on?'#ff204f':'#f3eefb'}"/><stop offset="1" stop-color="${on?'#cc1256':'#cfbee5'}"/></linearGradient>
 </defs>
 <g fill="url(#h${id})" stroke="${on?'#821137':'#312543'}" stroke-width="3.1" stroke-linejoin="round" stroke-linecap="round">
 <path d="M20 51L12 17L24 14L30 32L41 37L36 53Z"/>
 <path d="M32 47C29 32 28 24 36 17L31 8L39 4L44 13L49 12L48 3L57 3L58 13L63 15L69 7L76 12L70 20Q81 31 71 47L61 46C66 27 46 22 46 39L48 48Z"/>
 <path d="M59 47L84 34L88 43L69 53L92 50L93 60L63 66Z"/>
 <path d="M29 52C37 35 65 32 77 50C87 65 93 91 84 105Q79 111 66 106C41 99 16 85 13 68Z"/>
 <path d="M13 69Q3 44 19 34Q26 30 39 39L45 49C31 47 24 60 13 69Z"/>
 <path d="M40 46Q47 32 60 32L86 21L90 31Q66 39 59 53L52 61L43 57Z"/>
 <path fill="none" d="M16 66Q32 51 48 58C45 73 55 88 73 103M48 58Q62 47 76 54M49 72L36 69L27 75M55 84L64 72L64 64M59 90L48 88"/>
 <path fill="${on?'#a00638':'#423455'}" stroke="none" d="M31 59Q41 53 46 60Q39 61 40 69Q35 62 31 59M52 60Q61 50 72 55Q63 55 60 64Q58 59 52 60"/>
 <path fill="none" stroke="white" opacity=".58" stroke-width="2.4" d="M15 51Q16 42 23 40M72 60Q81 71 81 85M39 26Q43 19 52 19"/>
 </g></svg>`;
 const icon=d=>'<svg viewBox="0 0 32 32" fill="white"><path fill-rule="evenodd" d="'+d+'"/></svg>';
 const comment=icon('M2 14C2-2 30-2 30 14Q30 23 15 30L16 25Q2 25 2 14 M8 14a2 2 0 1 0 4 0a2 2 0 1 0-4 0M14 14a2 2 0 1 0 4 0a2 2 0 1 0-4 0M20 14a2 2 0 1 0 4 0a2 2 0 1 0-4 0');
 const bookmark=icon('M5 6Q5 3 8 3H24Q27 3 27 6V28Q27 30 25 29L16 23L7 29Q5 30 5 28Z');
 const send=icon('M2 27Q2 12 17 10V4Q17 2 19 4L30 14Q31 15 30 16L19 26Q17 28 17 26V20Q8 19 2 27');
 const music=icon('M12 6L28 2V22a5 4 0 1 1-3-4V9L15 12V25a5 4 0 1 1-3-4Z');
 window.showView=async i=>{
   if(i===4){
     layer.innerHTML='<div class="big">'+mark+'<h1>Серце Orysa</h1><div class="detail">'+[false,true].map((on,j)=>'<section>'+heart(on,j)+'<b>'+(on?'Після лайка':'До лайка')+'</b><hr><small>'+heart(on,j+2)+(on?'8 427':'8 426')+'</small></section>').join('')+'</div></div>';
     return;
   }
   let ids=[18,16,17,15,19,22].slice(0,[3,4,6,3][i]);
   const cameras=ids.map((n,j)=>'<div class="camera '+(j===1?'speaker':'')+'"><img src="/static/portrait-'+n+'.webp"></div>');
   cameras.splice([0,2,3,0][i],0,mark);
   layer.innerHTML='<div class="room r'+i+'">'+cameras.join('')+(i===3?'<div class="count">+7</div>':'')+'</div><div class="rail"><div class="author">'+mark+'</div><div>'+heart(i%2===1,5)+(i%2===1?'8 427':'8 426')+'</div><div>'+comment+'316</div><div>'+bookmark+'1 204</div><div>'+send+'582</div></div><div class="meta"><strong>Orysa Studio</strong><div>Північне сяйво</div><small>'+music+' Оригінальний звук · Orysa Studio</small></div>';
   await Promise.all([...layer.querySelectorAll("img")].map(im=>im.decode().catch(()=>{im.src="/static/portrait-16.webp"})));
 }
}
