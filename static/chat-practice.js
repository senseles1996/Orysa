// Local-only arena rounds. Their negative ids never identify chat messages.
(() => {
  "use strict";
  const games=window.OrysaBoards;
  if(!games?.arena)return;
  const version=document.currentScript?.src?new URL(document.currentScript.src).search:"";
  const text=(uk,en)=>document.documentElement.lang==="uk"?uk:en;
  const add=(root,tag,cls,label="")=>{
    const el=document.createElement(tag);
    el.className=cls;
    if(tag==="button")el.type="button";
    el.textContent=label;
    root.append(el);
    return el;
  };
  let serial=9000000000000;

  // A tap following a swipe can have pointerdown/up but no native click.
  // Commit a touch once on release, including taps. Keep native activation
  // for the keyboard, mouse and controls that this tracker did not claim.
  games.touchTrack=(surface,selector,grab)=>{
    let held,dragged=false,consumed=false;
    function track(e){
      const x=e.clientX,y=e.clientY,dx=x-held.x,dy=y-held.y;
      if(!dragged&&Math.hypot(dx,dy)>7){
        dragged=true;
        if(e.type==="pointermove")surface.setPointerCapture(e.pointerId);
      }
      const over=document.elementFromPoint(x,y)?.closest(selector);
      return held.actions.preview({x,y,dx,dy,drag:dragged,time:e.timeStamp,
        over:surface.contains(over)?over:null});
    }
    function stop(){
      if(!held)return;
      const {actions}=held;
      held=null;
      actions.clear();
    }
    surface.addEventListener("pointerdown",e=>{
      if(held||!e.isPrimary||e.button!==0||surface.closest('[aria-busy="true"]'))return;
      dragged=consumed=false;
      const source=e.target.closest(selector);
      if(!source||!surface.contains(source)||source.disabled)return;
      const actions=grab(source);
      if(!actions)return;
      source.setPointerCapture(e.pointerId);
      held={id:e.pointerId,x:e.clientX,y:e.clientY,actions};
      track(e);
    });
    surface.addEventListener("pointermove",e=>{if(e.pointerId===held?.id)track(e);});
    surface.addEventListener("pointerup",e=>{
      if(e.pointerId!==held?.id)return;
      const choice=track(e);
      stop();
      consumed=dragged||e.pointerType==="touch";
      if(consumed&&choice?.isConnected&&!choice.disabled&&!choice.closest('[aria-busy="true"]'))choice.click();
    });
    // Some touch engines follow the drag with a delayed compatibility click.
    surface.addEventListener("click",e=>{
      if(consumed&&e.isTrusted&&(e.pointerType||e.detail)){
        e.preventDefault();e.stopImmediatePropagation();
      }
    },true);
    for(const kind of ["pointercancel","lostpointercapture"])
      surface.addEventListener(kind,e=>{
        if(e.pointerId===held?.id&&(kind==="pointercancel"||!surface.hasPointerCapture(e.pointerId)))stop();
      });
    return stop;
  };

  // Controls exposed as soon as a shot ends can receive pointerup while
  // the UA still suppresses synthetic clicks following a fast swipe.
  games.tapButtons=bar=>games.touchTrack(bar,"button",source=>({
    preview({over,drag}){return !drag&&over===source?source:null;},
    clear(){}
  }));

  function guideDisc(grid){
    const stop=games.touchTrack(grid,"button[data-column]",()=>{
      let lane,landing;
      function clear(){
        lane?.classList.remove("disc-lane");
        landing?.classList.remove("disc-landing");
        lane=landing=null;
      }
      return {clear,preview({over}){
        if(over===lane)return lane;
        clear();
        if(!over||over.disabled)return;
        lane=over;
        landing=Array.from(lane.children).reverse().find(cell=>!cell.dataset.disc&&!cell.childElementCount);
        lane.classList.add("disc-lane");
        landing?.classList.add("disc-landing");
        return lane;
      }};
    });
    grid.closest("dialog")?.addEventListener("close",stop,{once:!grid.matches(".four-board")});
  }
  const fourGrid=document.querySelector(".four-panel .four-board");
  if(fourGrid)guideDisc(fourGrid);
  games.practiceOther=(game,t=text)=>{
    if(!["four","duel"].includes(game))return;
    const four=game==="four";
    const title=four?t("Чотири в ряд","Four in a row"):t("Рикошет","Ricochet");
    games.arena.rules[game]=four?
      t("Торкнись стовпця, щоб опустити бірюзову фішку. Збери чотири в ряд по горизонталі, вертикалі або діагоналі. Рахунок показує найдовший ряд кожного.",
        "Tap a column to drop a mint disc. Line up four across, down or diagonally. The score shows each player's longest line."):
      t("Торкнись цілі й натисни «Постріл» або змахни пальцем. У польоті торкнись поля для поштовху. Ви з ботом маєте по шість кульок на однакових рифах. Мушля дає 30 очок, кожна збережена кулька дає 50.",
        "Tap to aim, then Shoot, or flick to launch. Tap in flight to nudge once. You and the bot have six shots each on matching reefs. A shell catch earns 30 points and a spare shot earns 50.");
    const s={id:-(++serial),game,solo:true,status:"active",me:0,revision:0,board:{scores:[0,0]}};
    games.arena.practice({s,full:true,label:[title],ready:true,summary:t("Твій хід","Your turn"),move(){}});
  };

  // Both existing invitation dialogs keep their original actions and lifecycle.
  for(const [game,selector] of [["four",".four-panel .four-foot"],["duel",".duel-offer .duel-detail"]]){
    const foot=document.querySelector(selector);
    if(!foot||foot.querySelector(".practice-local"))continue;
    const button=add(foot,"button","practice-local",text("Грати самому","Play solo"));
    button.onclick=()=>{
      const dialog=foot.closest("dialog");
      if(!dialog?.open||dialog.getAttribute("aria-busy")==="true")return;
      dialog.close();
      games.practiceOther(game,text);
    };
  }

  function room(stage,s,t){
    const modal=stage.closest(".arena-room");
    const score=modal.querySelector(".arena-score"),status=modal.querySelector(".arena-status");
    const self=modal.querySelector(".arena-me"),coach=modal.querySelector(".arena-coach");
    const root=add(stage,"div","practice-layout");
    const field=add(root,"div","practice-field");
    const controls=add(root,"div","practice-controls");
    const copy=add(controls,"div","practice-copy");
    const title=add(copy,"strong","practice-title");
    const hint=add(copy,"span","practice-hint");
    const again=add(controls,"button","practice-again",t("Реванш","Rematch"));
    again.hidden=true;
    function update(a,b,turn,summary){
      if(!stage.isConnected)return;
      const value=a+" : "+b;
      if(score.textContent!==value)score.textContent=value;
      s.board.scores=[a,b];
      stage.dataset.turn=turn;
      const next=summary||(turn==="bot"?t("Хід бота","Bot playing"):t("Твій хід","Your turn"));
      if(status.textContent!==next)status.textContent=next;
      self.classList.toggle("arena-lit",turn==="you");
      coach?.classList.toggle("arena-lit",turn==="bot");
    }
    function finish(a,b,draw=false,moves,training=false){
      const result=draw||a===b?t("Нічия","Draw"):a>b?t("Твоя перемога!","You won!"):t("Бот переміг","Bot won");
      update(a,b,"over",result);
      title.textContent=result;
      again.hidden=false;
      stage.sound?.(a>=b?"goal":"miss");
      if(!training&&!draw&&a>b)stage.award?.({winner:0,scores:[a,b],moves});
    }
    return {field,controls,title,hint,again,update,finish};
  }

  function roundPicker(title,label,names,selected){
    const control=add(title.parentNode,"select","practice-choice");
    control.setAttribute("aria-label",label);
    names.forEach((name,index)=>{add(control,"option","",name).value=index;});
    control.value=String(selected);
    title.before(control);
    return control;
  }

  // All 69 four-cell lines, generated once for move evaluation and highlighting.
  const lines=[];
  for(const [dx,dy] of [[1,0],[0,1],[1,1],[-1,1]]){
    for(let y=0;y<6;y++)for(let x=0;x<7;x++){
      if(y+3*dy>5||x+3*dx<0||x+3*dx>6)continue;
      lines.push([0,1,2,3].map(i=>(y+i*dy)*7+x+i*dx));
    }
  }
  const order=[3,2,4,1,5,0,6];
  function lowest(cells,col){
    for(let i=35+col;i>=0;i-=7)if(!cells[i])return i;
    return -1;
  }
  function fourBot(cells,lookahead){
    // Look for wins, forced blocks and forks. Three plies give an explicit
    // upper bound on work on a phone, with no asynchronous search to cancel.
    function search(player,depth,alpha,beta){
      let score=0;
      for(const line of lines){
        let a=0,b=0;
        for(const i of line){
          if(cells[i]===1)a++;
          else if(cells[i]===2)b++;
        }
        if(b===4)return 10000+depth;
        if(a===4)return -10000-depth;
        if(!a)score+=b===3?32:b*b;
        else if(!b)score-=a===3?38:a*a;
      }
      if(depth===0)return score;
      let best=player===2?-Infinity:Infinity;
      for(const col of order){
        const slot=lowest(cells,col);
        if(slot<0)continue;
        cells[slot]=player;
        const value=search(3-player,depth-1,alpha,beta);
        cells[slot]=0;
        if(player===2){best=Math.max(best,value);alpha=Math.max(alpha,best);}
        else{best=Math.min(best,value);beta=Math.min(beta,best);}
        if(beta<=alpha)break;
      }
      return Number.isFinite(best)?best:0;
    }
    let choice=-1,best=-Infinity;
    for(const col of order){
      const slot=lowest(cells,col);
      if(slot<0)continue;
      cells[slot]=2;
      const value=search(1,lookahead,-Infinity,Infinity);
      cells[slot]=0;
      if(value>best){best=value;choice=col;}
    }
    return choice;
  }

  // A static brass and indigo rack; only the individual disc falls on a move.
  function rackArt(holder){
    if(!window.Orysa3D||matchMedia("(forced-colors: active)").matches)return [];
    const canvas=add(holder,"canvas","practice-rack");
    canvas.setAttribute("aria-hidden","true");
    const model=window.Orysa3D.scene(canvas,{width:7.90,elevation:14,yaw:0});
    if(!model)return [];
    const {box,cylinder}=model;
    const face={rx:90,metal:.56,rough:.29};
    const dark="#0d1734", gold="#e4b774";
    box(0,0,-.19,7.48,6.28,.34,"#313967",{round:.07,metal:.39});
    box(0,0,-.05,7.17,6.12,.14,"#425882",{metal:.28});
    for(const side of [-1,1]){
      box(side*3.67,0,-.08,.2,6.31,.51,"#35476e",{round:.05,metal:.45});
      box(side*3.67,0,.172,.053,6.03,.035,gold,{metal:.56});
      box(side*3.41,-3.14,0,.82,.16,1.12,dark,{round:.047});
      box(side*3.41,-3.14,.57,.66,.044,.04,gold);
      for(const end of [-1,1])cylinder(side*3.67,end*2.89,.21,.08,.082,gold,face);
    }
    box(0,3.055,-.07,7.24,.15,.52,"#8494d6",{round:.024,metal:.3});
    for(let col=-3;col<=3;col++)box(col,3.14,-.063,.75,.018,.232,dark);
    for(let row=0;row<6;row++)for(let x=-3;x<=3;x++){
      cylinder(x,2.5-row,.043,.466,.052,"#90a3ce",face);
      cylinder(x,2.5-row,.084,.425,.046,dark,face);
    }
    if(!model.draw())return [];
    holder.classList.add("practice-depth");
    return [null,"#40edcf","#ffaf48"].map((tint,i)=>{
      if(!i)return null;
      const tile=document.createElement("canvas");
      const art=window.Orysa3D.scene(tile,{width:2.1,pixelWidth:132,pixelHeight:132,density:1,elevation:14});
      if(!art)return null;
      art.cylinder(0,0,0,.995,.22,i===1?"#baffed":"#ffe3a8",face);
      art.ellipsoid(0,0,.096,.931,.931,.285,tint,{metal:.3,rough:.26});
      art.cylinder(0,0,.37,i===1 ? .47 : .20,.063,i===1?"#156369":"#934024",face);
      if(i===1)art.cylinder(0,0,.412,.305,.05,"#84ffe9",face);
      art.draw();
      return tile;
    });
  }

  games.four=(stage,s,_move,t)=>{
    const {field,title,hint,again,update,finish}=room(stage,s,t);
    const level=roundPicker(title,t("Суперник","Opponent"),[
      t("Новачок","Rookie"),t("Тактик","Tactician"),t("Майстер","Expert")],2);
    const board=add(field,"div","practice-four");
    board.dir="ltr";
    const art=rackArt(board);
    const grid=add(board,"div","practice-slots");
    guideDisc(grid);
    const cells=new Uint8Array(42), slots=[],columns=[];
    const labels=add(board,"div","practice-labels");
    labels.setAttribute("aria-hidden","true");
    const retry=add(title.parentNode,"button","practice-retry",t("Змінити хід","Retry move"));
    let n=0,turn=1,latest,delay,prior,training=false;
    // Replay just the final decision. Never promise a win for delaying a loss.
    function review(){
      if(!prior)return;
      const wins=(i,side)=>lines.some(row=>row.includes(i)&&row.every(j=>j===i||prior[j]===side));
      let block=null;
      for(const col of order){
        const i=lowest(prior,col);
        if(i<0)continue;
        if(wins(i,1))return {col,i,win:true};
        prior[i]=1;
        const exposed=order.some(c=>{
          const j=lowest(prior,c);
          return j>=0&&wins(j,2);
        });
        prior[i]=0;
        if(!exposed&&!block)block={col,i};
      }
      return block;
    }
    for(let col=0;col<7;col++){
      const button=add(grid,"button","practice-column");
      button.dataset.column=col;
      columns.push(button);
      add(labels,"span","",String(col+1));
      for(let row=0;row<6;row++)slots[row*7+col]=add(button,"span","practice-slot");
      button.onclick=()=>place(col,1);
      button.onkeydown=e=>{
        if(!["ArrowLeft","ArrowRight"].includes(e.key))return;
        e.preventDefault();
        const step=e.key==="ArrowLeft"?-1:1;
        for(let i=1;i<=7;i++){
          const target=columns[(col+7+i*step)%7];
          if(!target.disabled){target.focus({preventScroll:true});break;}
        }
      };
    }
    function refresh(){
      columns.forEach((button,col)=>{
        const stack=[];
        for(let i=col+35;i>=0;i-=7)if(cells[i])stack.push(cells[i]===1?t("твоя","yours"):t("бота","bot"));
        button.disabled=turn!==1||cells[col]!==0;
        button.setAttribute("aria-label",t("Стовпець ","Column ")+(col+1)+", "+
          (stack.length?stack.join(", "):t("порожній","empty")));
      });
    }
    function evaluate(){
      let win=null;
      const score=[0,0];
      for(const row of lines){
        let last=0,count=0;
        for(const i of row){
          const side=cells[i];
          count=side&&last===side?count+1:1;
          last=side;
          if(side)score[side-1]=Math.max(score[side-1],count);
          if(count===4)win=row;
        }
      }
      return {win,score};
    }
    function place(col,player){
      if(!stage.isConnected||player!==turn||col<0||col>6)return;
      const slot=lowest(cells,col);
      if(slot<0)return;
      if(player===1)prior=cells.slice();
      cells[slot]=player;
      level.disabled=true;
      n++;
      latest?.classList.remove("practice-last");
      latest=slots[slot];
      latest.classList.add("practice-last");
      const chip=add(latest,"i","practice-disc");
      chip.dataset.side=player;
      const fall=1+Math.floor(slot/7);
      chip.style.setProperty("--drop",-fall*120+"%");
      chip.style.setProperty("--fall",Math.sqrt(fall)*142+"ms");
      chip.style.setProperty("--rebound",-fall*120/36+"%");
      const source=art[player];
      if(source){
        const icon=add(chip,"canvas","");
        icon.width=source.width;icon.height=source.height;
        icon.getContext("2d").drawImage(source,0,0);
      }
      const {win,score}=evaluate();
      turn=win||n===42?0:3-player;
      refresh();
      if(!turn){
        for(const i of win||[])slots[i].classList.add("practice-win");
        finish(...score,!win,Math.ceil(n/2),training);
        hint.textContent=win?t("Чотири поспіль","Four in a row"):t("Поле заповнене","Board full");
        const alternative=win&&player===2&&review();
        if(alternative){
          retry.hidden=false;
          level.hidden=true;
          const number=alternative.col+1;
          slots[alternative.i].classList.add("practice-review");
          hint.textContent=alternative.win?
            t("Можна було виграти ходом у стовпець ","A winning move was available in column ")+number+".":
            t("Стовпець ","Column ")+number+t(" рятував від негайної поразки."," would have prevented the immediate loss.");
        }
      }else{
        stage.sound?.(player===1?"strike":"bump");
        update(...score,turn===1?"you":"bot");
        title.textContent=t("Хід ","Move ")+(n+1)+" / 42";
        if(turn===2)delay=setTimeout(()=>{
          if(stage.isConnected)place(fourBot(cells,+level.value),2);
        },470);
      }
    }
    retry.onclick=()=>{
      if(turn!==0||!prior||retry.hidden)return;
      // Restore only the previous decision and the bot's reply. A replay
      // stays local and ineligible for awards until a fresh match begins.
      slots.forEach((slot,i)=>{
        slot.className="practice-slot";
        if(!prior[i]&&cells[i])slot.replaceChildren();
      });
      cells.set(prior);
      n=cells.filter(Boolean).length;
      turn=1;
      training=true;
      retry.hidden=true;
      refresh();
      update(...evaluate().score,"you");
      title.textContent=t("Хід ","Move ")+(n+1)+" / 42";
      hint.textContent=t("Тренування без нагород. Спробуй інший стовпець.",
        "Practice without rewards. Try a different column.");
    };
    function start(){
      clearTimeout(delay);
      training=false;retry.hidden=true;level.hidden=false;
      cells.fill(0);turn=1;n=0;prior=null;
      level.disabled=false;
      slots.forEach(slot=>{slot.replaceChildren();slot.className="practice-slot";});
      again.hidden=true;
      update(0,0,"you");
      title.textContent=t("Хід 1 / 42","Move 1 / 42");
      hint.textContent=t("Торкнися стовпця, щоб опустити фішку. Збери чотири в ряд.",
        "Tap a column to drop a disc. Line up four discs.");
      refresh();
    }
    again.onclick=start;
    start();
  };

  // Both players use the existing local fixed-timestep reef engine. It can
  // restore either run from just the angles and optional nudge of each shot.
  games.duel=async(stage,s,_move,t)=>{
    const {field,controls,title,hint,again,update,finish}=room(stage,s,t);
    title.textContent=t("Готуємо риф…","Preparing the reef…");
    let create;
    try{
      ({create}=await import("/static/pet-bay.js"+version));
    }catch{
      if(!stage.isConnected)return;
      title.textContent=t("Не вдалося відкрити риф","Reef unavailable");
      again.hidden=false;
      again.textContent=t("Повторити","Retry");
      again.onclick=()=>games.practiceOther("duel",t);
      return;
    }
    if(!stage.isConnected)return;
    const sea=add(field,"div","practice-sea");
    const sky=add(sea,"canvas","practice-sky");
    sky.setAttribute("aria-hidden","true");
    const pitch=add(sea,"canvas","practice-aim");
    pitch.tabIndex=0;
    const fire=add(controls,"button","practice-fire");
    const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
    const launch=t("Постріл","Shoot"), push=t("Поштовх","Nudge");
    const shots=[[],[]],scores=[0,0],complete=[false,false];
    const duel={reef:0,shots:[]};
    const reefs=[0,1,4];
    const choice=roundPicker(title,t("Вибери риф","Choose reef"),[
      t("Лагуна","Lagoon"),t("Риф","Reef"),t("Глибини","Deep sea")],0);
    let side=0,round=0,pointer=null,flight=false,between=true,frame=0,stamp=0,timer,virtualHeight;
    const world={
      t,duel,reduced,rank:1,size:0,mode:"run",
      sky:sky.getContext("2d"),ctx:pitch.getContext("2d"),
      place(){},
      effect(kind){
        if(kind==="bank")stage.sound?.("rail",.53);
        else if(kind==="push")stage.sound?.("strike",.48);
      },
      announce(message){if(!side)hint.textContent=message;},
      status(points){
        if(!between&&points!==scores[side]){
          scores[side]=points;
          update(...scores,side?"bot":"you");
          stage.sound?.("bump");
        }
      }
    };
    const game=create(world);
    pitch.setAttribute("aria-label",game.controls);
    pitch.setAttribute("aria-keyshortcuts","ArrowLeft ArrowRight ArrowUp ArrowDown Enter Space");
    function size(){
      const w=sea.clientWidth,h=sea.clientHeight;
      if(!stage.isConnected||!w||!h)return;
      const d=Math.min(devicePixelRatio||1,2);
      for(const canvas of [sky,pitch]){
        canvas.width=Math.round(w*d);canvas.height=Math.round(h*d);
        canvas.getContext("2d").setTransform(d,0,0,d,0,0);
      }
      // The arena already owns the header/footer. Eliminate the reserved
      // space of the standalone game without cropping its playable extent.
      virtualHeight=h+45;
      game.layout(w,virtualHeight,-98);
      if(round)game.paint();
    }
    function tick(now){
      frame=0;
      if(!stage.isConnected||!flight)return;
      const delta=Math.min(.08,(now-stamp)/1000);
      stamp=now;
      game.step(delta*(side?2.2:1));
      if(!between&&!side)game.updateAction(fire);
      game.paint();
      if(flight)frame=requestAnimationFrame(tick);
    }
    duel.onAim=shot=>{
      choice.disabled=true;
      if(!flight){
        flight=true;
        stamp=performance.now();
        frame=requestAnimationFrame(tick);
        stage.sound?.("strike");
      }
      fire.textContent=side?launch:push;
      if(side)hint.textContent=t("Кулька бота в польоті","Bot shot in flight");
      fire.disabled=true;
    };
    function release(){
      if(pointer!==null&&pitch.hasPointerCapture(pointer))pitch.releasePointerCapture(pointer);
      pointer=null;
      game.cancel();
    }
    duel.onShot=shot=>{
      flight=false;
      between=true;
      release();
      shots[side].push(shot);
      const run=game.duelState();
      complete[side]=run.done;
      scores[side]=run.score;
      fire.disabled=true;
      update(...scores,side?"bot":"you");
      if(complete[0]&&complete[1]){
        finish(...scores);
        hint.textContent=game.stage()+" · "+t("Очки ","Score ")+scores.join(" : ");
        fire.hidden=true;
        return;
      }
      const next=complete[1-side]?side:1-side;
      timer=setTimeout(()=>prepare(next),reduced?90:360);
    };

    // Evaluate a handful of possible bank angles on the bot's own reef. The
    // same reset path is used for prediction, actual play and re-entering a turn.
    function plan(){
      const history=shots[1];
      let best=-Infinity,steps=0;
      for(const column of [-23,-15,-8,0,8,15,23]){
        const aim=column+Math.floor(Math.random()*7)-3;
        duel.shots=[...history,[aim*45]];
        game.reset();
        const value=game.duelState().score+Math.random()*28;
        if(value>best){best=value;steps=aim;}
      }
      return steps;
    }
    function prepare(player){
      if(!stage.isConnected)return;
      side=player;
      between=true;
      release();
      const steps=side?plan():0;
      duel.shots=shots[side];
      game.reset();
      game.resumeDuel();
      for(let i=0;i<Math.abs(steps);i++)game.keyDown({key:steps>0?"ArrowRight":"ArrowLeft"});
      between=false;
      const used=shots[side].length;
      title.textContent=(side?t("Бот","Bot"):t("Ти","You"))+"  ·  "+t("Постріл ","Shot ")+(used+1)+" / 6";
      hint.textContent=side?t("Бот прицілюється…","Bot aiming…"):
        t("Торкнись цілі й натисни «Постріл» або змахни пальцем.","Tap to aim, then Shoot, or flick to launch.");
      fire.disabled=!!side;
      fire.textContent=launch;
      update(...scores,side?"bot":"you");
      game.paint();
      if(side)timer=setTimeout(()=>{
        if(stage.isConnected)game.keyDown({key:"Enter"});
      },reduced?120:490);
    }
    function start(selected=round%reefs.length){
      if(!virtualHeight)return;
      clearTimeout(timer);
      flight=false;cancelAnimationFrame(frame);
      shots[0]=[];shots[1]=[];
      scores.fill(0);complete.fill(false);
      round=selected+1;
      choice.value=String(selected);choice.disabled=false;
      duel.reef=reefs[selected];
      again.hidden=true;fire.hidden=false;
      prepare(0);
    }
    function point(e){
      const r=pitch.getBoundingClientRect();
      return {x:(e.clientX-r.left)/r.width,y:(e.clientY-r.top)/virtualHeight};
    }
    const canPlay=()=>stage.isConnected&&!side&&!between;
    pitch.onpointerdown=e=>{
      if(!canPlay()||pointer!==null||!e.isPrimary||e.button!==0)return;
      pointer=e.pointerId;
      pitch.setPointerCapture(pointer);
      game.down(point(e));game.paint();
    };
    pitch.onpointermove=e=>{
      if(pointer!==e.pointerId)return;
      game.move(point(e));
      if(!flight)game.paint();
    };
    pitch.onpointerup=e=>{
      if(pointer!==e.pointerId)return;
      pointer=null;
      game.up(point(e));game.paint();
    };
    pitch.onlostpointercapture=pitch.onpointercancel=e=>{if(pointer===e.pointerId){release();game.paint();}};
    const blur=()=>{if(pointer!==null){release();game.paint();}};
    window.addEventListener("blur",blur);
    pitch.onkeydown=e=>{
      if(!canPlay()||!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","Enter"," "].includes(e.key))return;
      e.preventDefault();game.keyDown(e);game.paint();
    };
    fire.onclick=()=>{if(canPlay())game.keyDown({key:"Enter"});};
    choice.onchange=()=>{if(!choice.disabled&&!flight)start(+choice.value);};
    again.onclick=()=>start();
    const resize=new ResizeObserver(()=>{
      if(pointer!==null)release();
      size();if(!round)start();
    });
    resize.observe(sea);
    const dispose=new MutationObserver(()=>{
      if(stage.isConnected)return;
      clearTimeout(timer);cancelAnimationFrame(frame);
      window.removeEventListener("blur",blur);
      resize.disconnect();dispose.disconnect();
    });
    dispose.observe(stage.parentElement,{childList:true});
    size();start();
  };
})();
