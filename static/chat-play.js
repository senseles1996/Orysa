// Only the currently open arena owns a stream. Pointer samples coalesce while
// rendering independently from the authoritative server snapshots.
(()=>{
  "use strict";
  const games=window.OrysaBoards;
  if(!games)return;

  function result(stage,value,message){
    const group=document.createElement("div");
    group.className="sport-result";
    const heading=document.createElement("strong");
    heading.textContent=value;
    group.append(heading,message);
    stage.replaceChildren(group);
  }
  function connect({stage,s,t,modal,score,status,again,box,self,other}){
    let socket,timer,retry,latest,sample=null,last=0,seen=0,failures=0,done=false;
    const me=s.me;
    const club=window.OrysaSports?.club;
    const skin=stage.dataset.skin=club?.equipped(s.game)||"classic";
    const game=window.OrysaLive.mount(stage,{game:s.game,me,t,skin,
      send(x,z){
        sample=[Math.round(x*10000)/10000,Math.round(z*10000)/10000];
        transmit();
      }
    });
    function state(key,value){
      if(modal.dataset.connection!==key)modal.dataset.connection=key;
      if(status.textContent!==value)status.textContent=value;
      other.classList.toggle("arena-lit",key==="live");
      self.classList.toggle("arena-lit",key==="live");
    }
    function transmit(){
      const now=performance.now();
      if(socket?.readyState!==WebSocket.OPEN||socket.bufferedAmount>2048||now-last<(sample?20:420))return;
      socket.send(JSON.stringify(sample));
      last=now;sample=null;
    }
    function close(){
      clearInterval(timer);clearTimeout(retry);sample=null;
      if(socket){socket.onclose=socket.onmessage=socket.onopen=null;socket.close();socket=null;}
    }
    function offline(){
      close();
      if(done||!stage.isConnected)return;
      if(latest)game.update(latest,false);
      state("lost",t("Пауза · з’єднання…","Paused · reconnecting…"));
      if(!document.hidden){
        if(failures>=5){
          state("lost",t("Немає з’єднання","Connection lost"));
          reconnect.hidden=false;
        }else retry=setTimeout(open,350*2**failures++);
      }
    }
    const reconnect=document.createElement("button");
    reconnect.type="button";reconnect.className="arena-reconnect";
    reconnect.textContent=t("Підключитися знову","Reconnect");
    reconnect.hidden=true;stage.append(reconnect);
    reconnect.onclick=()=>{failures=0;open();};
    function open(){
      reconnect.hidden=true;
      close();
      if(done||document.hidden||!stage.isConnected)return;
      state("connecting",t("Підключення…","Connecting…"));
      const ws=socket=new WebSocket((location.protocol==="https:"?"wss://":"ws://")+location.host+"/api/arena");
      seen=performance.now();
      ws.onopen=()=>{
        ws.send(JSON.stringify({peer:box.dataset.pollUser||"",id:s.id,csrf:csrfToken()}));
        seen=performance.now();last=0;
      };
      ws.onmessage=e=>{
        const {frame,active}=JSON.parse(e.data);
        if(!stage.isConnected||done)return;
        seen=performance.now();failures=0;
        const display=frame.scores[me]+" : "+frame.scores[1-me];
        if(score.textContent!==display)score.textContent=display;
        if(!active)sample=null;
        latest=frame;game.update(frame,active);
        if(frame.done){
          done=true;
          const message=frame.winner===me?t("Твоя перемога","You won"):t("Суперник переміг","Opponent won");
          state("complete",message);again.hidden=false;
          modal.dataset.status="complete";
          game.destroy();close();result(stage,display,message);
          if(s.solo)club?.finish(stage,s.game,frame,me,t);
          stage.sport?.offerReplay();
          stage.award?.(frame);
          if(!s.solo)box.dispatchEvent(new Event("chatrefresh"));
        }else if(active){
          const deuce=frame.limit===11&&Math.min(...frame.scores)>=10;
          const service=frame.serve===me?t("Твоя подача","Your serve"):t("Прийом","Receive");
          const scoreLine=deuce?(frame.scores[0]===frame.scores[1]?t("Рівно","Deuce"):
            frame.scores[me]>frame.scores[1-me]?t("Твоя перевага","Your advantage"):t("Їхня перевага","Advantage away")):
            t("Наживо · до ","Live · first to ")+frame.limit;
          state("live",frame.limit===11&&frame.countdown?service:frame.rally>=2?
            t("Серія · ","Rally · ")+frame.rally:scoreLine);
        }else state("waiting",s.solo?t("Пауза","Paused"):t("Чекаємо на друга","Waiting for friend"));
      };
      ws.onclose=e=>{
        if([1008,4009].includes(e.code)){
          close();game.destroy();done=true;
          state("closed",e.code===4009?t("Гра в іншій вкладці","Playing in another tab"):t("Матч недоступний","Match unavailable"));
          if(!s.solo)box.dispatchEvent(new Event("chatrefresh"));
        }else offline();
      };
      timer=setInterval(()=>{
        if(!stage.isConnected)return destroy();
        if(performance.now()-seen>3800)return offline();
        transmit();
      },25);
    }
    const visibility=()=>document.hidden?offline():open();
    function destroy(){
      document.removeEventListener("visibilitychange",visibility);
      window.removeEventListener("online",open);
      window.removeEventListener("offline",offline);
      close();if(!done)game.destroy();
      done=true;
    }
    document.addEventListener("visibilitychange",visibility);
    window.addEventListener("online",open);
    window.addEventListener("offline",offline);
    open();
    return {destroy};
  }

  function videoId(raw){
    try{
      const url=new URL(raw.trim());
      if(url.protocol!=="https:"||url.username||url.password||url.port)return "";
      const id=/^(www\.)?youtu\.be$/.test(url.hostname)?url.pathname.slice(1):
        /^(?:(?:www\.|m\.|music\.)?youtube\.com|(?:www\.)?youtube-nocookie\.com)$/.test(url.hostname)?
          url.pathname==="/watch"?url.searchParams.get("v"):url.pathname.match(/^\/(?:embed|shorts|live)\/([\w-]{11})\/?$/)?.[1]:"";
      return id&&/^[\w-]{11}$/.test(id)?id:"";
    }catch{return "";}
  }

  function layout({modal,head,title,add,t}){
    const cinema=games.cinema;
    const slot=add(modal,"div","arena-film");
    const menu=add(modal,"form","arena-video-choice");
    const input=add(menu,"input","arena-link");
    input.placeholder=t("Посилання YouTube","YouTube link");
    input.type="url";input.maxLength=2048;input.autocomplete="off";
    input.setAttribute("aria-label",input.placeholder);
    const load=add(menu,"button","arena-load",t("Відкрити","Open"));
    load.type="submit";
    const message=add(menu,"small","");
    const choose=add(head,"button","arena-icon arena-video");
    const size=add(head,"button","arena-icon arena-size");
    title.after(choose,size);
    choose.innerHTML='<svg width="23" height="23" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="4" fill="none" stroke="currentColor" stroke-width="1.8"/><path fill="currentColor" d="M10 8.5v7l6-3.5Z"/></svg>';
    const label=(button,value)=>{button.title=value;button.setAttribute("aria-label",value);};
    let shared=false,fullscreen=false;
    const control=add(head,"button","arena-icon arena-sync");control.hidden=true;
    control.onclick=()=>cinema.bar.querySelector(".together-play").click();
    function mirror(){
      const play=cinema.bar.querySelector(".together-play");
      control.hidden=play.hidden;control.disabled=play.disabled;
      control.replaceChildren(...[...play.childNodes].map(n=>n.cloneNode(true)));
      label(control,play.getAttribute("aria-label"));
    }
    const observer=new MutationObserver(()=>{
      if(!shared)return;
      if(cinema.active())mirror();else resetVideo();
    });
    function sizing(){
      const half=modal.classList.contains("arena-half");
      const small=!half&&!modal.classList.contains("arena-with-video")&&modal.dataset.game==="puzzle";
      label(size,small?t("Пів екрана","Half screen"):half?t("Розгорнути","Expand"):
        document.fullscreenElement?t("Вийти з повного екрана","Exit full screen"):t("На весь екран","Fullscreen"));
      size.hidden=!small&&!half&&!document.fullscreenEnabled;
      size.innerHTML='<svg width="21" height="21" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2" fill="none" aria-hidden="true"><path d="'+
        (small?'M3 4h18v16H3zM3 11h18':document.fullscreenElement&&!half?'M10 4v6H4m10-6v6h6M4 14h6v6m10-6h-6v6':'M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6')+'"/></svg>';
    }
    function resetVideo(){
      observer.disconnect();control.hidden=true;
      if(shared)cinema.place(null);
      shared=false;slot.replaceChildren();slot.hidden=menu.hidden=true;input.value="";
      modal.classList.remove("arena-with-video","arena-link-open");
      choose.setAttribute("aria-pressed","false");label(choose,t("Грати з YouTube","Play with YouTube"));
      sizing();
    }
    function watch(){
      menu.hidden=true;slot.hidden=false;
      modal.classList.remove("arena-half","arena-link-open");
      modal.classList.add("arena-with-video");
      choose.setAttribute("aria-pressed","true");label(choose,t("Прибрати відео","Hide video"));
      sizing();
    }
    function share(){
      watch();shared=true;cinema.place(slot);mirror();
      observer.observe(cinema.bar,{attributes:true,subtree:true,childList:true,attributeFilter:["hidden","data-track","disabled","aria-label"]});
    }
    choose.onclick=()=>{
      if(!slot.hidden||!menu.hidden){
        if(shared)cinema.suspend();
        return resetVideo();
      }
      if(cinema?.active())return share();
      menu.hidden=false;modal.classList.add("arena-link-open");
      message.textContent=document.body.classList.contains("solo-page")?t("Відео відкриється над грою.","Video will open above the game."):t("Тільки для тебе. Для спільного відео спершу запусти YouTube у «Разом».","Just for you. For shared video, start YouTube in Together first.");
      input.focus();
    };
    menu.onsubmit=e=>{
      e.preventDefault();
      const id=videoId(input.value);
      if(!id){message.textContent=t("Встав HTTPS-посилання на одне відео YouTube.","Paste an HTTPS link to one YouTube video.");return;}
      if(cinema?.active())return share();
      watch();
      const frame=add(slot,"iframe","together-youtube");
      frame.title=t("Відео YouTube","YouTube video");
      frame.referrerPolicy="origin";
      frame.allow="autoplay; encrypted-media; picture-in-picture; fullscreen";frame.allowFullscreen=true;
      frame.src="https://www.youtube-nocookie.com/embed/"+id+"?playsinline=1&controls=1&autoplay=1";
      choose.focus();
    };
    size.onclick=async()=>{
      if(modal.dataset.game==="puzzle"&&slot.hidden){
        modal.classList.toggle("arena-half");sizing();return;
      }
      try{
        if(!document.fullscreenElement){
          await document.documentElement.requestFullscreen();fullscreen=true;
        }else await document.exitFullscreen();
      }catch{size.hidden=true;}
    };
    document.addEventListener("fullscreenchange",sizing);
    function reset(){
      resetVideo();modal.classList.remove("arena-half");
      if(fullscreen&&document.fullscreenElement===document.documentElement)document.exitFullscreen().catch(()=>{});
      fullscreen=false;
    }
    resetVideo();
    return {reset,start(){sizing();if(cinema?.active())share();}};
  }
  games.play={connect,result,layout};
})();
