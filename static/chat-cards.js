// All playable cards and public table data come from the viewer's own snapshot.
(() => {
  "use strict";
  const suits = {C:"♣", D:"♦", H:"♥", S:"♠"};
  const label = c => (c[0] === "T" ? "10" : c[0]) + suits[c[1]];
  function add(parent, tag, cls, value = "") {
    const item = document.createElement(tag);
    item.className = cls;
    item.textContent = value;
    if (tag === "button") item.type = "button";
    parent.append(item);
    return item;
  }

  // Only the visible stock size, completed tricks and opponent count are needed.
  // No opponent ranks, order, face textures or hidden card data enter the scene.
  function table(felt, durak, stock, count) {
    if (!window.Orysa3D || matchMedia("(forced-colors:active)").matches) return;
    const canvas = add(felt, "canvas", "oc-board");
    canvas.setAttribute("aria-hidden","true");
    const world = window.Orysa3D.scene(canvas, {width:10, elevation:53, yaw:0});
    if (!world) { canvas.remove(); return; }
    const {box, cylinder} = world;
    const velvet = durak ? "#096052" : "#193d76";
    const back = durak ? "#81243c" : "#112b59";
    const foil = "#f2bd6a", ivory = "#fff5da", gold = {metal:.65, rough:.3};
    box(0,-.15,0,10,.3,14,velvet,{rough:1});
    // Narrow walnut rails with a brass fillet, recessed centre medallion.
    for(const side of [-1,1]){
      box(side*4.88,.02,0,.28,.28,14,"#5e3226",{round:.08});
      box(side*4.74,.13,0,.047,.07,14,foil,gold);
      box(side*4.55,.01,0,.023,.02,14,"#e4ad67");
    }
    cylinder(0,.008,0,1.65,.009,durak?"#399884":"#4578a5");
    cylinder(0,.018,0,1.61,.01,velvet,{rough:1});
    function blank(x,y,z,ry) {
      const a = ry*Math.PI/180;
      function layer(dy,w,h,d,tint,angle=0,u=0,v=0){
        box(x+u*Math.cos(a)+v*Math.sin(a), y+dy, z+v*Math.cos(a)-u*Math.sin(a),
            w,h,d,tint,{ry:ry+angle,rough:.65});
      }
      layer(0,1.19,.054,1.78,ivory);
      layer(.031,1.09,.01,1.67,back);
      layer(.042,.96,.009,1.54,foil);
      layer(.051,.89,.008,1.47,back);
      layer(.061,.5,.008,.5,foil,45);
      layer(.07,.32,.008,.32,back,45);
      layer(.076,.13,.006,.13,ivory,45);
      for(const u of [-.31,.31]) for(const v of [-.56,.56])
        layer(.061,.105,.009,.105,foil,45,u,v);
    }
    const dark = durak ? "#063d37" : "#10234c";
    if(stock){
      // One face-down pack for Durak, one pair of cards per won trick in Deberts.
      const height = durak ? stock*.019 : stock*.036;
      box(-3.53,.026,.28,1.34,.04,1.96,dark,{ry:12});
      box(-3.61,.05+height/2,.2,1.19,height,1.78,"#d5c8ad",{ry:12});
      for(let i=.08;i<height;i+=.1)
        box(-3.61,.05+i,.2,1.2,.023,1.79,"#9c876d",{ry:12});
      blank(-3.61,.09+height,.2,12);
    }
    const fan = Math.min(count,4);
    if(fan)box(3.58,.024,.18,1.84,.039,1.92,dark,{ry:-7});
    for(let i=0;i<fan;i++){
      const offset=i-(fan-1)/2;
      blank(3.54+offset*.19,.08+i*.12,.15+offset*offset*.068,-offset*10);
    }
    world.draw();
  }

  const motion=()=>!matchMedia("(prefers-reduced-motion:reduce)").matches &&
    !matchMedia("(forced-colors:active)").matches;
  const center=(rect,x=.5,y=.5)=>({x:rect.left+rect.width*x,y:rect.top+rect.height*y});
  const inside=(area,x,y)=>x>=area.left&&x<=area.right&&y>=area.top&&y<=area.bottom;
  function position(node,table){
    if(!table.width||!table.height)return;
    const p=center(node.getBoundingClientRect());
    return {x:(p.x-table.left)/table.width,y:(p.y-table.top)/table.height};
  }
  // A chat row survives panel replacement. Solo games use the arena dialog.
  // Only remember public table faces and positions, never either player's hand.
  const scenes=new WeakMap();

  function replay(shell,felt,stats,s,previous,scene,card,faces,hand) {
    if(!shell.isConnected||document.hidden||!motion()||!shell.animate)return;
    const room=shell.getBoundingClientRect(), table=felt.getBoundingClientRect();
    if(!table.width||!table.height)return;
    const b=s.board, middle=center(table), rival=center(table,.85,.5);
    const local=previous?.turn===s.me;
    const from=local ? (previous.release?center(table,previous.release.x,previous.release.y):center(room,.5,.85)) : rival;
    const h=Math.min(70,table.height*.54), w=h*.68;
    const point=(p,angle=0,scale=1,tilt=0)=>`perspective(380px) translate3d(${p.x-middle.x}px,${p.y-middle.y}px,0) rotateZ(${angle}deg) rotateX(${tilt}deg) scale(${scale})`;
    // Travel above the clipping rectangle of the felt. The real hand stays
    // interactive, including while collecting a trick or dealing a follow-up.
    function fly(c,frames,duration,delay=0){
      const ghost=card(shell,c);
      ghost.classList.add("oc-fly");
      ghost.setAttribute("aria-hidden","true");
      Object.assign(ghost.style,{left:middle.x-room.left-w/2+"px",top:middle.y-room.top-h/2+"px",
        width:w+"px",height:h+"px",animation:"none",pointerEvents:"none"});
      const flight=ghost.animate(frames,{duration,delay,fill:"both",easing:"ease-in-out"});
      flight.oncancel=flight.onfinish=()=>ghost.remove();
    }
    const launch=(target,angle,duration=1)=>[
      {transform:point(from,local?-11:18,local?1:.7,local?20:54),offset:0},
      {transform:point({x:(from.x+target.x)/2,y:(from.y+target.y)/2-17},-angle,1.09,-13),offset:.4*duration},
      {transform:point(target,angle,1,2),offset:.74*duration}
    ];
    for(const [c,item] of faces){
      const spot=position(item,table), target=center(table,spot.x,spot.y);
      scene.table.push({c,...spot});
      if(!previous||previous.table.some(p=>p.c===c))continue;
      const angle=item.previousElementSibling?.classList.contains("oc-card")?5:0;
      const scale=` scale(${item.offsetWidth/w},${item.offsetHeight/h})`;
      fly(c,[...launch(target,angle+4),{transform:point(target,angle)+scale}],265);
      item.animate([{opacity:0},{opacity:0}],265);
    }
    if(!previous||!previous.table.length||b.table.length)return;
    if(s.game==="deberts"){
      if(b.last[0]!==previous.table[0].c||b.last.length!==2)return;
      // The winner keeps the lead, including on zero-point tricks. The
      // match winner on trick nine can be different from the trick winner.
      const badge=stats.children[b.turn===s.me?1:2], score=center(badge.getBoundingClientRect());
      const lead={x:middle.x-w*.43,y:middle.y-3}, reply={x:middle.x+w*.43,y:middle.y+3};
      const collect=[
        {transform:point(middle,-5,.93),offset:.69,opacity:1},
        {transform:point(score,9,.48,38),opacity:0}
      ];
      const start=previous.table[0];
      fly(b.last[0],[{transform:point(center(table,start.x,start.y))},{transform:point(lead,-8),offset:.25},
        {transform:point(lead,-8),offset:.53},...collect],520);
      fly(b.last[1],[...launch(reply,7,.51),
        {transform:point(reply,7),offset:.53},...collect],520);
      badge.animate([{transform:"scale(1)"},{transform:"scale(1.11)",color:"#ffda98"},{transform:"scale(1)"}],
        {delay:390,duration:230});
    }else{
      // A new attacker means the old attack was beaten. Otherwise the
      // defender took the cards, even if the server ended the round early.
      const taken=b.attacker===previous.attacker;
      const own=taken&&b.attacker!==s.me;
      const end=own?center(room,.5,.8):taken?rival:center(table,.1,.36);
      previous.table.forEach(({c,x,y},i)=>{
        const item=own&&hand.get(c);
        const rect=item&&item.getBoundingClientRect();
        const dest=rect&&inside(room,rect.left,rect.top)?center(rect):end;
        fly(c,[{transform:point(center(table,x,y),i%2?5:0,.8)},
          {transform:point(middle,i%2?-5:4,.9,-12),offset:.41,opacity:1},
          {transform:point(dest,taken?10:-26,.55,50),opacity:0}],305,i*12);
      });
    }
  }

  // A card can be placed on the felt, flicked towards it or pulled back
  // into the hand. A failed gesture has no effect on the actual deck.
  function throwCards(shell,hand,felt,scene) {
    window.OrysaBoards.touchTrack(hand,"button.oc-card",source=>{
      if(scene.sent)return;
      const origin=source.getBoundingClientRect(),room=shell.getBoundingClientRect();
      const table=felt.getBoundingClientRect();
      const still=!motion();
      let ghost,previous,vx=0,vy=0,retreat=false;
      return {
        preview({x,y,dx,dy,time,drag,over}) {
          const tx=Math.max(table.left-x,Math.min(0,table.right-x));
          const ty=Math.max(table.top-y,Math.min(0,table.bottom-y));
          if(previous){
            const dt=time-previous.time;
            const mx=x-previous.x,my=y-previous.y;
            if(Math.hypot(mx,my)>1)retreat=tx*mx+ty*my<0;
            if(dt>0){
              const damping=Math.exp(-dt/45);
              vx=vx*damping+(1-damping)*(x-previous.x)/dt;
              vy=vy*damping+(1-damping)*(y-previous.y)/dt;
            }
          }
          previous={x,y,time};
          if(!drag)return over===source?source:null;
          if(!ghost){
            ghost=add(shell,"span","oc-card oc-fly");
            ghost.classList.toggle("oc-red",source.classList.contains("oc-red"));
            for(const part of source.children)ghost.append(part.cloneNode(true));
            ghost.setAttribute("aria-hidden","true");
            Object.assign(ghost.style,{left:origin.left-room.left+"px",top:origin.top-room.top+"px",
              height:origin.height+"px",width:origin.width+"px"});
            source.classList.add("oc-held");
          }
          const tilt=still?0:Math.min(16,Math.max(-16,10*vx));
          ghost.style.transform="translate("+dx+"px,"+(dy-12)+"px) rotate("+tilt+"deg)";
          // Project the decaying release velocity just far enough for a
          // short deliberate flick. Never throw across the screen edge.
          // Also require the finger's displacement to be toward the nearest
          // edge. A reversal can still have residual forward velocity.
          const toward=tx*vx+ty*vy>0&&tx*dx+ty*dy>0;
          const flick=toward&&!retreat&&Math.hypot(dx,dy)>26&&Math.hypot(vx,vy)>.55&&
            [35,70,105].some(ms=>inside(table,x+ms*vx,y+ms*vy));
          const ready=inside(table,x,y)||(flick&&inside(room,x,y));
          felt.classList.toggle("oc-ready",ready);
          return ready?source:null;
        },
        clear(){
          source.classList.remove("oc-held");
          felt.classList.remove("oc-ready");
          if(!ghost)return;
          if(still||!ghost.animate){ghost.remove();return;}
          scene.release=position(ghost,table);
          // touchTrack submits a successful drop synchronously after clear().
          // Otherwise coast back, including on pointercancel or lost capture.
          queueMicrotask(()=>{
            const accepted=scene.sent;
            if(!accepted)delete scene.release;
            const returnTo=accepted?ghost.style.transform+" scale(.93)":"translate(0,0) rotate(0deg)";
            const settle=ghost.animate([{transform:ghost.style.transform},{transform:returnTo,opacity:0}],
              {duration:accepted?240:165,easing:"ease-out"});
            settle.onfinish=settle.oncancel=()=>ghost.remove();
          });
        }
      };
    });
  }

  function cards(root, s, move, t) {
    const b = s.board, durak = s.game === "durak", animate=motion();
    const done = s.status === "complete", mine = b.turn === s.me;
    const shell = add(root, "div", "ob-cards");
    shell.dataset.deck = s.game;
    const host=root.closest(".ob-row,dialog")||root;
    const before=scenes.get(host);
    const previous=before&&before.id===s.id&&before.game===s.game&&before.me===s.me&&
      before.revision+1===s.revision?before:null;
    const scene={id:s.id,game:s.game,me:s.me,revision:s.revision,turn:b.turn,attacker:b.attacker,table:[]};
    const faces=new Map(),buttons=new Map();
    scene.study=!!(before?.study&&before.id===s.id&&before.game===s.game&&before.me===s.me);
    let pick=null,confirm;
    function describe(c){
      const trump=c[1]===b.trump;
      if(!durak){
        // Preview a resolved trick only when the other card is already public.
        const value=card=>({J:card[1]===b.trump?20:2,"9":card[1]===b.trump?14:0,
          A:11,T:10,K:4,Q:3})[card[0]]||0;
        const lead=b.table[0];
        if(!lead)return label(c)+(trump?t(" · козир"," · trump"):"")+" · "+value(c)+t(" очк."," pts");
        const ranks=trump?"78QKTA9J":"789JQKTA";
        const wins=c[1]===lead[1]?ranks.indexOf(c[0])>ranks.indexOf(lead[0]):trump;
        const last=b.hand.length===1;
        return label(c)+(wins?t(" · Тобі +"," · Yours +"):t(" · Супернику +"," · Rival +"))+
          (value(c)+value(lead)+(last?10:0))+(last?t(" (з +10)"," (incl. +10)"):"");
      }
      if(b.attacker===s.me)return label(c)+(b.table.length?t(" · збіг за рангом"," · matching rank"):
        trump?t(" · вихід козирем"," · trump lead"):t(" · перший хід"," · lead"));
      const lead=b.table[b.table.length-1];
      return label(c)+(lead[1]===c[1]?t(" · старша за "," · outranks "):t(" · козир б’є "," · trumps "))+label(lead);
    }
    scenes.set(host,scene);
    const trump = b.up ? label(b.up) : suits[b.trump];
    const stats = add(shell, "div", "oc-stats");
    add(stats, "span", "oc-trump", t("Козир ", "Trump ") + trump);
    if (durak) {
      add(stats, "span", "", t("Колода ", "Deck ") + b.stock);
      add(stats, "span", "", t("Суперник ", "Opponent ") + b.count);
    } else {
      add(stats, "span", "", t("Ти ", "You ") + b.score[s.me]);
      add(stats, "span", "", t("Суперник ", "Opponent ") + b.score[1-s.me]);
    }
    const felt = add(shell, "div", "oc-felt");
    felt.dir = "ltr";
    const tricks = durak ? 0 : 9 - Math.max(b.hand.length, b.count);
    table(felt, durak, durak ? b.stock : tricks, b.count);
    function card(parent, c, button = false) {
      const item = add(parent, button ? "button" : "span", "oc-card");
      item.classList.toggle("oc-red", "HD".includes(c[1]));
      add(item, "span", "", c[0] === "T" ? "10" : c[0]);
      add(item, "span", "oc-suit", suits[c[1]]);
      if(!button&&parent!==shell){
        faces.set(c,item);
        if((previous&&shell.animate)||!animate)item.style.animation="none";
      }
      if (button) {
        buttons.set(c,item);
        if(scene.study)item.setAttribute("aria-pressed","false");
        const columns = durak ? 6 : 5;
        const i = parent.childElementCount-1;
        const width = Math.min(columns,b.hand.length-i+i%columns);
        const offset = i%columns-(width-1)/2;
        item.style.setProperty("--oc-tilt", offset*2+"deg");
        item.style.setProperty("--oc-rise", Math.abs(offset)*1.35+"px");
        if (!s.revision&&animate) {
          item.classList.add("oc-deal");
          item.style.setProperty("--oc-delay", i*24+"ms");
        }
        item.setAttribute("aria-label", label(c));
        item.disabled = !b.legal.includes(c);
        item.classList.toggle("oc-unavailable", mine && item.disabled);
        item.onclick = () => {
          if(item.disabled||!item.isConnected||scene.sent)return;
          if(scene.study){
            select(pick===c?null:c);
            return;
          }
          scene.sent=true;
          if(!scene.release&&motion())scene.release=position(item,felt.getBoundingClientRect());
          const request=move({play:c});
          const reset=()=>{
            if(scenes.get(host)===scene){scene.sent=false;delete scene.release;}
          };
          request?.then?.(reset,reset);
        };
      }
      return item;
    }
    if (durak) {
      for (let i = 0; i < b.table.length; ++i) {
        const pair = add(felt, "div", "oc-pair");
        card(pair, b.table[i]);
        if (i < b.covered * 2) card(pair, b.table[++i]);
      }
      if (!b.table.length) add(felt, "span", "oc-empty", done ? "✓" :
        (b.attacker === s.me ? t("Твоя атака", "You lead") : t("Твій захист", "You defend")));
    } else {
      if (b.last.length) {
        const last = add(felt, "div", "oc-last");
        const won=(b.table.length?1-b.turn:b.turn)===s.me;
        add(last, "span", "", won?t("Твоя взятка","Your trick"):t("Взятка суперника","Their trick"));
        add(last, "span", "", b.last.map(label).join("  ") + "  +" + b.points);
      }
      if (b.table.length) card(felt, b.table[0]);
      else add(felt, "span", "oc-empty", done ? "✓" : t("Хід ", "Trick ") + (10-b.hand.length) + "/9");
    }

    let prompt;
    if (done) prompt = b.winner === null ? t("Нічия", "Draw") :
      b.winner === s.me ? t("Твоя перемога!", "You won!") : t("Перемога суперника", "Opponent won");
    else if (!mine) prompt = t("Хід суперника", "Their turn");
    else if (!durak) prompt = b.table.length ? t("Відповідай на хід", "Follow the lead") : t("Торкнися карти", "Tap a card to play");
    else if (b.attacker !== s.me) prompt = b.legal.length === 1 ?
      t("Немає чим бити", "No cover") : t("Відбий або забери", "Cover or take");
    else if (b.taking) prompt = t("Суперник бере", "They take");
    else if (b.table.length) prompt = b.legal.length === 1 ?
      t("Усі карти відбито", "All covered") : t("Можеш підкинути", "Throw in?");
    else prompt = t("Торкнися карти", "Tap a card to play");
    const actions = add(shell, "div", "oc-actions");
    window.OrysaBoards.tapButtons?.(actions);
    const status=add(actions, "span", "", prompt);
    status.setAttribute("role","status");
    function select(c){
      pick=c;
      confirm.hidden=!c;
      for(const [face,button] of buttons){
        button.classList.toggle("oc-picked",face===c);
        if(scene.study)button.setAttribute("aria-pressed",String(face===c));
        else button.removeAttribute("aria-pressed");
      }
      for(const [face,item] of faces){
        const linked=durak&&c&&(b.attacker===s.me?face[0]===c[0]:face===b.table.at(-1));
        item.classList.toggle("oc-target",!!linked);
      }
      status.textContent=c?describe(c):scene.study?t("Обери карту для розбору","Pick a card to study"):prompt;
    }
    if(!done&&mine&&b.hand.some(c=>b.legal.includes(c))){
      const study=add(actions,"button","oc-option oc-study",t("Розбір","Study"));
      confirm=add(actions,"button","oc-option oc-confirm",t("Зіграти","Play"));
      study.setAttribute("aria-pressed",String(scene.study));
      study.onclick=()=>{
        scene.study=!scene.study;
        study.setAttribute("aria-pressed",String(scene.study));
        select(null);
      };
      confirm.onclick=()=>{
        if(!pick||scene.sent)return;
        scene.study=false;
        try{buttons.get(pick).click();}finally{scene.study=true;}
      };
      select(null);
    }
    if(animate&&shell.animate)requestAnimationFrame(()=>{
      replay(shell,felt,stats,s,previous,scene,card,faces,buttons);
    });
    if (done) return;
    if (b.legal.includes("take")) {
      add(actions, "button", "oc-option", t("Беру", "Take")).onclick = () => move({play:"take"});
    }
    if (b.legal.includes("pass")) {
      const text = b.taking ? t("Готово", "Done") : t("Бито", "Pass");
      add(actions, "button", "oc-option", text).onclick = () => move({play:"pass"});
    }
    const hand = add(shell, "div", durak ? "oc-hand" : "oc-hand oc-deberts");
    hand.dir = "ltr";
    for (const c of b.hand) card(hand, c, true);
    if(mine)throwCards(shell,hand,felt,scene);

    const about = add(shell, "button", "oc-about", durak ?
      t("Як грати в підкидного?", "Throw-in rules") :
      t("Короткий деберц · правила", "Short Deberts · rules"));
    const help = durak ?
      t("Бий старшою картою тієї ж масті або козирем. Підкидай карти того ж рангу, що на столі. До 6 атак за раунд. Позбудься всіх карт першим.",
        "Cover with a higher card of the same suit or a trump. Throw in ranks on the table, up to six attacks per round. Empty your hand first.") :
      t("Одна роздача без торгу й комбінацій. Ходи в масть. Якщо її немає, грай козирем. Козир перебивай за можливості. Козирні J і 9 дають 20 і 14. A, 10, K, Q і звичайний J дають 11, 10, 4, 3 та 2. Остання взятка дає ще 10. Виграє найвищий рахунок.",
        "One deal without bidding or melds. Follow suit, else trump. Overtrump if possible. Trump J and 9 score 20 and 14. A, 10, K, Q and plain J score 11, 10, 4, 3 and 2. Last trick adds 10. High score wins.");
    const rules = add(shell, "div", "oc-help", help);
    rules.hidden = true;
    about.setAttribute("aria-expanded", "false");
    about.onclick = () => {
      rules.hidden = !rules.hidden;
      about.setAttribute("aria-expanded", String(!rules.hidden));
    };
  }

  window.OrysaBoards.durak = window.OrysaBoards.deberts = cards;
})();
