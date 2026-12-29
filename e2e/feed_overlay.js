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
 const tool='<div class="toolbar">'+['M9 6a3 3 0 1 1 6 0v6a3 3 0 0 1-6 0z M5 11a7 7 0 0 0 14 0M12 18v3M9 21h6','M5 5h9q2 0 2 2v10q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M16 10l6-4v12l-6-4','M9 5v14M15 5v14','M2 15c0-9 20-9 20 0l-4 2-2-4H8l-2 4z'].map(d=>'<div class="action"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"><path d="'+d+'"/></svg></div>').join('')+'</div>';
 window.showView=async i=>{
   const name=['loop','duet','stack','bridge','loop'][i];
   layer.innerHTML='<div class="'+name+'">'+pair+(name==='loop'?infinity:mark)+'</div>'+(i===4?tool:'');
   await Promise.all([...layer.querySelectorAll('img')].map(img=>img.decode()));
 }
}
