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

  // A card can be placed on the felt, flicked towards it or pulled back
  // into the hand. A failed gesture has no effect on the actual deck.
  function throwCards(shell,hand,felt) {
    window.OrysaBoards.touchTrack(hand,"button.oc-card",source=>{
      const origin=source.getBoundingClientRect(),room=shell.getBoundingClientRect();
      const table=felt.getBoundingClientRect();
      const inside=(area,x,y)=>x>=area.left&&x<=area.right&&y>=area.top&&y<=area.bottom;
      const still=matchMedia("(prefers-reduced-motion:reduce)").matches;
      let ghost,previous,vx=0,vy=0;
      return {
        preview({x,y,dx,dy,time,drag,over}) {
          if(previous){
            const dt=time-previous.time;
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
          const toward=(x-table.left-table.width/2)*vx+(y-table.top-table.height/2)*vy<0;
          const flick=toward&&Math.hypot(dx,dy)>26&&Math.hypot(vx,vy)>.55&&
            [35,70,105].some(ms=>inside(table,x+ms*vx,y+ms*vy));
          const ready=inside(table,x,y)||(flick&&inside(room,x,y));
          felt.classList.toggle("oc-ready",ready);
          return ready?source:null;
        },
        clear(){
          source.classList.remove("oc-held");
          felt.classList.remove("oc-ready");
          ghost?.remove();
        }
      };
    });
  }

  function cards(root, s, move, t) {
    const b = s.board, durak = s.game === "durak";
    const done = s.status === "complete", mine = b.turn === s.me;
    const shell = add(root, "div", "ob-cards");
    shell.dataset.deck = s.game;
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
      if (button) {
        const columns = durak ? 6 : 5;
        const i = parent.childElementCount-1;
        const width = Math.min(columns,b.hand.length-i+i%columns);
        const offset = i%columns-(width-1)/2;
        item.style.setProperty("--oc-tilt", offset*2+"deg");
        item.style.setProperty("--oc-rise", Math.abs(offset)*1.35+"px");
        if (!s.revision) {
          item.classList.add("oc-deal");
          item.style.setProperty("--oc-delay", i*24+"ms");
        }
        item.setAttribute("aria-label", label(c));
        item.disabled = !b.legal.includes(c);
        item.classList.toggle("oc-unavailable", mine && item.disabled);
        item.onclick = () => move({play:c});
      }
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
        add(last, "span", "", t("Взятка", "Last trick"));
        add(last, "span", "", b.last.map(label).join("  ") + "  +" + b.points);
      }
      if (b.table.length) card(felt, b.table[0]);
      else add(felt, "span", "oc-empty", done ? "✓" : t("Хід ", "Trick ") + (10-b.hand.length) + "/9");
    }

    let prompt;
    if (done) prompt = b.winner === null ? t("Нічия", "Draw") :
      b.winner === s.me ? t("Твоя перемога!", "You won!") : t("Перемога суперника", "Opponent won");
    else if (!mine) prompt = t("Хід суперника", "Their turn");
    else if (!durak) prompt = b.table.length ? t("Відповідай на хід", "Follow the lead") : t("Змахни карту на стіл", "Flick a card onto the table");
    else if (b.attacker !== s.me) prompt = b.legal.length === 1 ?
      t("Немає чим бити", "No cover") : t("Відбий або забери", "Cover or take");
    else if (b.taking) prompt = t("Суперник бере", "They take");
    else if (b.table.length) prompt = b.legal.length === 1 ?
      t("Усі карти відбито", "All covered") : t("Можеш підкинути", "Throw in?");
    else prompt = t("Змахни карту на стіл", "Flick a card onto the table");
    const actions = add(shell, "div", "oc-actions");
    add(actions, "span", "", prompt).setAttribute("role", "status");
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
    if(mine)throwCards(shell,hand,felt);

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
