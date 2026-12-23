// Boards belong to real message IDs. The media session and draft stay mounted.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user], [data-practice-hall]");
  const games = window.OrysaBoards;
  if (!box || !games || document.querySelector('[data-face="assistant"].chat-face')) return;
  const hall=box.hasAttribute("data-practice-hall");
  const path = hall?"/play":"/messages/" + encodeURIComponent(box.dataset.pollUser) + "/board";
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const arena=games.arena;
  const extended=["pool","hockey","tennis","tower","penalty"];
  const big=s=>s.game==="sky"||extended.includes(s.game)||s.game==="puzzle"&&s.board?.tiles.length>=30;
  const labels = {
    sky: [t("Хмарна варта","Sky Patrol"),t("3 на 3 · одночасні залпи","3 vs 3 · simultaneous volleys")],
    pool: [t("Більярд","Pool"), t("5 режимів · пул і піраміда","5 modes · pool and pyramid")],
    hockey: [t("Аерохокей","Air hockey"), t("Наживо · до 5 голів","Live · first to 5 goals")],
    tennis: [t("Настільний теніс","Table tennis"), t("Соло до 5 або 11 · удвох до 5","Solo to 5 or 11 · versus to 5")],
    tower: [t("Вежа маяка","Beacon House"), t("Наввипередки · 12 поверхів","Race · 12 floors")],
    penalty: [t("Пенальті","Penalty kicks"), t("По 5 ударів","5 kicks each")],
    puzzle: [t("Пазл","Puzzle"), t("Від 9 до 50 частин","9 to 50 pieces")],
    sketch: [t("Домалюй","Draw together"),t("24 лінії по черзі","Take turns drawing 24 strokes")],
    fleet: [t("Морський бій","Sea battle"), t("4 кораблі · поле 6 × 6","4 ships · 6 × 6")],
    durak: [t("Дурень","Durak"), t("Підкидний · 36 карт","Throw-in · 36 cards")],
    deberts: [t("Деберц","Deberts"), t("9 взяток · без торгу","9 tricks · no bidding")],
    race: [t("Мініперегони","Mini race"), t("6 секторів · оберіть маневр","6 sections · pick a manoeuvre")],
    detective: [t("Детектив","Detective"), t("Одна справа · різні підказки","One case · different clues")]
  };
  // Local artwork for the game shelf. No user content in SVG markup.
  const art = {
    puzzle:'<g transform="rotate(-9 36 28)"><rect x="15" y="8" width="43" height="40" rx="8" fill="#38275b"/><path fill="#ffe1ac" d="M15 26V15q0-7 7-7h13v7a5 5 0 1 1 0 7v5h-7a5 5 0 1 0-7 0Z"/><path fill="#eab6ff" d="M15 29h10a3.5 3.5 0 1 1 0-4v4h10v6a5 5 0 1 0 0 7v6H22q-7 0-7-7Z"/><path fill="#ff829b" d="M37 30h6a5 5 0 1 0 8 0h7v11q0 7-7 7H37V38a3.5 3.5 0 1 1 0-2Z"/><path fill="#a7ffdf" transform="rotate(14 52 15)" d="M42 4h14q6 0 6 6v13h-7a4 4 0 1 1-6 0h-7v-6a4 4 0 1 0 0-7Z"/></g>',
    sketch:'<g transform="rotate(8 35 28)"><rect x="13" y="8" width="42" height="39" rx="6" fill="#feecd6"/><path d="M21 23c17-23 3 23 13 11s10-5 10 2" fill="none" stroke="#bc5c91" stroke-linecap="round" stroke-width="3.5"/></g><g transform="rotate(38 48 26)"><rect x="43" y="2" width="11" height="33" rx="3" fill="#ffbb54"/><path d="M43 35h11l-5.5 11Z" fill="#ffddad"/><path d="M46 41h5l-2.5 5Z" fill="#543153"/><path d="M43 9h11" stroke="#5d3671" stroke-width="4"/><path d="M46 12v21" stroke="#fff1bc" stroke-width="2"/></g>',
    fleet:'<g fill="#b1f7ff"><path d="M8 26h56l-12 13H23Z"/><path d="M18 24v-6h9l4-8h10v8h8l4 6ZM36 13V5h2v8Z"/></g><path d="M7 26h57l-4 4H11" fill="#fff"/><path stroke="#39668b" stroke-width="3" d="M25 33h4m4 0h4m4 0h4m-12-18h6"/><path fill="none" stroke="#51f1e1" stroke-width="3" stroke-linecap="round" d="M6 40q6-6 12 0t12 0t12 0t12 0t12 0M15 46q5-4 10 0t10 0t10 0t10 0"/>',
    race:'<path stroke="#ffd59b" stroke-width="2" stroke-linecap="round" d="M4 22h14M8 28h12M2 35h14"/><path fill="#25183e" d="m13 27 11-4 9-10h15l9 11 11 5v9H13Z"/><path fill="#ff7864" d="m12 25 12-4 8-10h18l10 13 8 3 1 8H11Z"/><path fill="#351f48" d="m29 22 6-8h5v8Zm14-8h5l7 8H43Z"/><path fill="#ffda99" d="m11 27 54-2 4 5H11Z"/><g fill="#352344" stroke="#ffdfb5" stroke-width="3"><circle cx="23" cy="36" r="6"/><circle cx="56" cy="36" r="6"/></g><path stroke="#ffa297" stroke-width="2" stroke-linecap="round" d="M17 45h46"/>',
    detective:'<g transform="rotate(-10 34 25)"><rect x="14" y="8" width="34" height="38" rx="5" fill="#f9d79e"/><path stroke="#ba875e" stroke-width="2" d="M20 17h20M20 23h11M20 29h14M20 35h6"/></g><path stroke="#342447" stroke-linecap="round" stroke-width="8" d="m45 31 13 13"/><circle cx="38" cy="24" r="13" stroke="#fff3bc" stroke-width="4" fill="#382749"/><path fill="none" stroke="#abfff3" stroke-linecap="round" stroke-width="3" d="M32 24q0-6 6-6M52 38l6 6"/>'
  };
  function artwork(game) {
    let drawing=art[game];
    if(game==="durak" || game==="deberts"){
      const suit=game==="durak" ? '<path d="M36 15C34 19 25 24 28 30q3 4 7 0l-2 6h6l-2-6q4 4 7 0c3-6-6-11-8-15Z" fill="#213352"/>' :
        '<path d="m36 15 8 11-8 11-8-11Z" fill="#d23959"/>';
      drawing='<rect transform="rotate(-20 35 42)" fill="#fcaf68" stroke="#fff1dd" stroke-width="2" x="16" y="8" width="28" height="38" rx="5"/><g transform="translate(6) rotate(12 36 25)"><rect fill="#fff9ee" x="21" y="5" width="30" height="42" rx="5"/>'+suit+'</g>';
    }
    return '<svg aria-hidden="true" focusable="false" viewBox="0 0 72 54">'+drawing+'</svg>';
  }
  const images = {journey:"arrival",loft:"world-loft",moon:"miso-collection"};
  const photoURL = opt => opt.photo ? "/attach/" + opt.photo : "/static/" + images[opt.image] + ".webp";
  const known = new Map(), pending = new Set(), deleted = new Set();
  let blocked = false, opening = false;
  function bambooGarden(){
    const modal=el(document.body,"dialog","bamboo-garden");
    modal.style.cssText="padding:0;border:0;background:#09242c;color:white;width:100vw;height:100dvh;max-width:none;max-height:none;margin:0";
    const canvas=el(modal,"canvas","");
    canvas.width=800;canvas.height=1200;
    canvas.style.cssText="display:block;width:min(100vw,66.666dvh);height:min(150vw,100dvh);margin:auto;position:absolute;inset:0;touch-action:none";
    const close=el(modal,"button","", "×");
    close.style.cssText="position:absolute;right:8px;top:calc(8px + env(safe-area-inset-top));border:none;border-radius:50%;background:#ffffff22;color:white;width:44px;height:44px;font-size:26px";
    close.setAttribute("aria-label",t("Закрити","Close"));
    close.onclick=()=>modal.close();
    modal.onclose=()=>modal.remove();
    modal.showModal();
    const c=canvas.getContext("2d");
    let level=1,step=0,drag=null,miss=false;
    const key="orysa.bamboo.level";
    try{level=Math.min(30,Math.max(1,parseInt(localStorage.getItem(key),10)||1));}catch{}
    function layout(){
      let seed=level*913;
      const random=()=>((seed=seed*16807%2147483647)/2147483647);
      const count=3+Math.floor((level-1)/10);
      const stems=Array.from({length:count},(_,i)=>({x:(i+.5)*800/count,y:390+random()*430}));
      for(let i=count-1;i>0;i--){
        const j=Math.floor(random()*(i+1));
        [stems[i],stems[j]]=[stems[j],stems[i]];
      }
      return stems;
    }
    let stems=layout();
    function circle(x,y,r,color){
      c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
    }
    function label(str,y,size,color="#fff6dc",x=400){
      c.fillStyle=color;c.font="600 "+size+"px system-ui";c.textAlign="center";c.fillText(str,x,y);
    }
    function draw(){
      const sky=c.createLinearGradient(0,0,0,1200);
      sky.addColorStop(0,"#101934");sky.addColorStop(.6,"#26746a");sky.addColorStop(1,"#06222b");
      c.fillStyle=sky;c.fillRect(0,0,800,1200);
      circle(400,480,168,"#fff4bf18");circle(400,480,145,"#ffeeba");
      for(let i=0;i<30;i++){
        c.fillStyle="#06293238";c.fillRect(i*29,270+180*Math.sin(i*42),12,920);
        circle((i*137)%800,280+i*23,3,"#ffffa780");
      }
      label(t("Бамбуковий сад","Bamboo Garden"),140,48);
      label(t("Рівень ","Level ")+level+" / 30",198,32);
      stems.forEach(({x,y},i)=>{
        const done=i<step,top=done?y+52:y-125;
        const green=c.createLinearGradient(x-39,0,x+39,0);
        green.addColorStop(0,"#116652");green.addColorStop(.4,"#95cf76");green.addColorStop(1,"#146348");
        c.fillStyle=green;c.fillRect(x-39,top,78,995-top);
        for(let h=top+106;h<995;h+=145){
          c.fillStyle="#305e44";c.fillRect(x-43,h,86,9);
          c.fillStyle="#bcdf85";c.fillRect(x-42,h-4,84,5);
        }
        c.fillStyle="#def098";c.beginPath();c.ellipse(x,top,39,10,0,0,7);c.fill();
        if(done){
          c.shadowBlur=42;c.shadowColor="#ffae42";
          circle(x,y-70,46,"#ffa245");c.shadowBlur=0;
          circle(x,y-70,29,"#ffe78b");
        }else{
          const color=i===step?"#ffdb79":"#d3f5de";
          c.fillStyle=color;c.fillRect(x-60,y-6,120,12);
          circle(x,y-65,34,color);label(i+1,y-52,38,"#123846",x);
        }
      });
      const won=step===stems.length;
      label(won?(level===30?t("Сад сяє! Почати знову","Garden lit! Restart"):t("Далі  →","Next  →")):
        miss?t("Спробуй по золотій лінії","Try the gold line"):t("Зріж по золотій лінії пальцем","Swipe across the gold line"),1090,36,"#ffdf8d");
    }
    function point(e){
      const r=canvas.getBoundingClientRect();
      return {x:(e.clientX-r.left)*800/r.width,y:(e.clientY-r.top)*1200/r.height};
    }
    canvas.onpointerdown=e=>{
      if(!e.isPrimary)return;
      const p=point(e);
      if(step===stems.length){
        if(p.y<995)return;
        level=level%30+1;step=0;stems=layout();
        try{localStorage.setItem(key,String(level));}catch{}
        draw();return;
      }
      canvas.setPointerCapture(e.pointerId);drag=p;
    };
    canvas.onpointercancel=()=>{drag=null;};
    canvas.onpointerup=e=>{
      if(!drag||!e.isPrimary)return;
      const a=drag,b=point(e),{x,y}=stems[step];
      drag=null;
      miss=!(Math.min(a.x,b.x)<=x-30&&Math.max(a.x,b.x)>=x+30&&
        Math.abs(a.y-y)<62&&Math.abs(b.y-y)<62);
      if(!miss)step++;
      draw();
    };
    draw();
  }
  function el(parent, tag, cls, text = "") {
    const node = document.createElement(tag);
    if (tag === "button") node.type = "button";
    node.className = cls;
    node.textContent = text;
    parent.append(node);
    return node;
  }
  const request = data => postJson(path, data, AbortSignal.timeout(12000));
  const failed = t("Немає відповіді. Спробуй ще раз.","No response. Please try again.");
  function myMove(s) {
    const b=s.board;
    if(!b||s.status!=="active")return false;
    if(b.live)return true;
    if(b.parallel)return !b.done;
    if(s.game==="fleet")return b.turn;
    if(s.game==="race"||s.game==="detective"||s.game==="penalty"||s.game==="sky")return b.pick===null;
    return s.game==="puzzle"||b.turn===null||b.turn===s.me;
  }
  function summary(s){
    const b=s.board;
    if(s.status==="active"){
      if(b.live)return t("Матч наживо","Live match");
      if(b.parallel)return b.done?t("Фініш · суперник ","Finished · rival ")+b.other+"/12":t("Суперник ","Rival ")+b.other+"/12";
      if(s.solo&&s.bot)return t("Хід бота","Bot playing");
      if(s.solo&&s.game==="puzzle")return t("Соло","Solo");
      if(s.game==="puzzle")return t("Зібрано ","Solved ")+b.scores.reduce((a,b)=>a+b,0)+"/"+b.tiles.length;
      if(s.game==="race"||s.game==="detective"||s.game==="penalty"||s.game==="sky")return myMove(s)?t("Твій вибір","Your pick"):t("Вибір прийнято","Pick saved");
      return myMove(s)?t("Твій хід","Your turn"):t("Хід друга","Their turn");
    }
    if(s.solo&&s.game==="tower")return b.scores[0]+t(" з 36 очок"," out of 36");
    if(s.solo&&s.game==="puzzle")return t("Пазл зібрано","Puzzle solved");
    if(s.game==="sketch")return t("Малюнок готовий","Drawing complete");
    if(s.game==="puzzle")return t("Зібрано разом","Solved together");
    if(s.game==="detective")return b.lives?t("Справу розкрито","Case solved"):t("Спроби вичерпано","Out of tries");
    const result=s.game==="race"?b.scores[s.me]-b.scores[1-s.me]:b.winner==null?0:b.winner===s.me?1:-1;
    return result===0?t("Нічия","Draw"):result>0?t("Твоя перемога","You won"):s.solo?t("Бот переміг","Bot won"):t("Перемога друга","They won");
  }
  let paintShelf=()=>{};
  function refreshShelf(){
    const rounds=[...known.values()].filter(s=>s.status==="active" && s.board && s.until>Date.now() &&
      box.contains(document.getElementById("msg-"+s.id)))
      .sort((a,b)=>Number(myMove(b))-Number(myMove(a))||b.id-a.id);
    box.dispatchEvent(new CustomEvent("boardturn",{detail:rounds.some(myMove)}));
    paintShelf(rounds);
  }
  function resume(s,hub){
    const row=document.getElementById("msg-"+s.id);
    if(blocked||!row||!box.contains(row))return;
    hub.close();
    if(big(s))return arena.expect(s.id);
    row.querySelector('.ob-fold[aria-expanded="false"]')?.click();
    requestAnimationFrame(()=>row.scrollIntoView({block:"center"}));
  }
  function remember(s, force = false) {
    if (blocked || !s || deleted.has(s.id) || !games[s.game] || !box.isConnected) return;
    const old = known.get(s.id);
    if (old && old.revision > s.revision) return;
    if (s.board?.photo && deleted.has(s.board.photo)) {
      delete s.board.photo;
      s.board.image = "journey";
    }
    const row = document.getElementById("msg-" + s.id);
    if (!row || !box.contains(row)) return;
    const previous = row.querySelector(".ob-panel");
    const focus = previous?.contains(document.activeElement) && document.activeElement.matches(":focus-visible")
      ? document.activeElement.dataset.slot ?? "fold" : null;
    if (!force && previous && old?.revision === s.revision && old.status === s.status &&
        old.board?.photo === s.board?.photo) return;
    s.until = Date.now() + s.remaining * 1000;
    known.set(s.id, s);
    refreshShelf();
    const folded = previous?.classList.contains("ob-folded") || (!old && s.status === "complete");
    const panel = document.createElement("div");
    panel.className = "ob-panel";
    panel.dataset.game = s.game;
    panel.dataset.revision = s.revision;
    panel.dataset.status = s.status;
    row.classList.add("ob-row");
    if (previous) previous.replaceWith(panel);
    else row.querySelector(".bubble > p").after(panel);
    const head = el(panel, "div", "ob-head");
    const fold = el(head, "button", "ob-fold", labels[s.game][0]);
    const active = s.status === "active";
    if (!s.board) {
      arena.close(s.id);
      fold.disabled = true;
      el(head,"span","ob-count",s.status === "closed" ? t("Закрито","Closed") : t("Час вийшов","Expired"));
      return;
    }
    if (s.game === "puzzle") {
      const n = s.board.scores[0] + s.board.scores[1];
      el(head, "span", "ob-count", n+" / "+s.board.tiles.length);
    }
    const status=el(panel,"div","ob-state");
    status.dataset.ready=String(myMove(s));
    el(status,"span","",summary(s));
    if(!active){
      const scores=s.game==="race"||s.game==="sky"||extended.includes(s.game)?s.board.scores:s.game==="deberts"?s.board.score:null;
      if(scores)el(status,"strong","",scores[s.me]+" : "+scores[1-s.me]);
      const again=el(status,"button","ob-again",["sketch","puzzle","detective"].includes(s.game)?t("Ще раз","Again"):t("Реванш","Rematch"));
      again.onclick=()=>{if(!blocked&&panel.isConnected)games.restart?.(s.game);};
    }
    const body = el(panel, "div", "ob-body");
    const note = el(panel, "div", "ob-note");
    note.setAttribute("role","status");
    function collapse(value) {
      panel.classList.toggle("ob-folded",value);
      fold.setAttribute("aria-expanded", String(!value));
      body.hidden = value;
    }
    const full=big(s);
    collapse(folded && !full);
    fold.onclick = () => collapse(!body.hidden);
    if (active) {
      const close = el(head,"button","ob-stop","×");
      close.setAttribute("aria-label",t("Завершити гру","End game"));
      close.onclick = () => {
        note.textContent = "";
        el(note,"button","ob-end",t("Завершити для обох","End for both")).onclick = () => send("close");
        el(note,"button","ob-keep",t("Назад","Back")).onclick = () => note.replaceChildren();
      };
    } else {
      el(head,"span","ob-done","✓").setAttribute("aria-label",t("Завершено","Finished"));
    }
    async function send(action, move) {
      if (blocked || pending.has(s.id) || !panel.isConnected || !active) return;
      pending.add(s.id);
      panel.setAttribute("aria-busy","true");
      note.replaceChildren();
      try {
        const res = await request({action, id:s.id, revision:s.revision, move});
        remember(res.board);
      } catch (err) {
        // Recover the current board after a racing move or lost response.
        if (blocked || !box.isConnected) return;
        if ([401,403,423].includes(err.status)) return clear();
        try {
          const next = (await request({action:"open",id:s.id})).board;
          remember(next, true);
          const hint = row.querySelector(".ob-note");
          if (hint && next.status === "active" && (err.status === 409 || next.revision === s.revision))
            arena.error(s.id,hint.textContent=t("Поле оновлено. Повтори хід.","Board updated. Try your move again."));
        } catch {
          // A transport failure can leave the local controls locked. Rebuild
          // the last known revision. A late write cannot be applied twice.
          if(!blocked&&panel.isConnected&&known.get(s.id)===s)remember(s,true);
          const banner=row.querySelector(".ob-note");
          if(banner)banner.textContent=failed;
          arena.error(s.id,failed);
          box.dispatchEvent(new Event("chatrecovered"));
        }
      } finally {
        pending.delete(s.id);
        panel.removeAttribute("aria-busy");
      }
    }
    const move=data=>send("move",data);
    if(!full)games[s.game](body,s,move,t);
    arena.bind({s,body,panel,move,full,summary:summary(s),label:labels[s.game],ready:myMove(s)});
    if (focus !== null) {
      const next = panel.querySelector('[data-slot="' + focus + '"]:enabled') ||
        (focus !== "fold" && body.querySelector("button:enabled")) || fold;
      next.focus({preventScroll:true});
    }
  }

  games.puzzle = (root, s, move) => {
    if(s.solo || s.board.tiles.length>=30)return games.photoPuzzle(root,s,move,t,photoURL);
    const {tiles,size,scores,last} = s.board;
    const done = s.status === "complete";
    const field = el(root,"div","ob-puzzle");
    field.style.setProperty("--size",size);
    const src = photoURL(s.board);
    let pick = null;
    tiles.forEach((piece, index) => {
      const tile = el(field,"button","ob-tile");
      tile.dataset.piece = piece;
      tile.dataset.slot = index;
      tile.disabled = index === piece;
      tile.setAttribute("aria-label",t("Місце ","Slot ")+(index+1)+t(", фрагмент ",", piece ")+(piece+1));
      if (last?.includes(index)) tile.classList.add("ob-moved");
      // Move only the solid piece. Its touch target stays on the board so
      // elementFromPoint can identify the destination under a captured finger.
      const pieceBody = el(tile,"span","ob-solid");
      pieceBody.setAttribute("aria-hidden","true");
      const crop = el(el(pieceBody,"span","ob-face"),"img","ob-crop");
      crop.alt = "";
      crop.draggable = false;
      crop.src = src;
      crop.style.left = -(piece % size) * 100 + "%";
      crop.style.top = -Math.floor(piece / size) * 100 + "%";
      tile.onclick = () => {
        if (field.classList.contains("ob-show") || pending.has(s.id)) return;
        const from = pick;
        pick?.setAttribute("aria-pressed","false");
        pick = null;
        if (!from) {
          pick = tile;
          pick.setAttribute("aria-pressed","true");
        } else if (from !== tile) move({a:Number(from.dataset.slot),b:index});
      };
    });
    const foot = el(root,"div","ob-help");
    if (done) {
      foot.textContent = t("Зібрано разом! ","Solved together! ") + scores[s.me] + " + " + scores[1-s.me] + " = " + tiles.length;
      return;
    }
    // A drag and a two-tap swap must result in the same single server move.
    // Keep the board model untouched until the authenticated response arrives.
    let drag=null, suppressClick=false;
    function cancelDrag(){
      if(!drag)return;
      drag.tile.classList.remove("ob-drag");
      drag.tile.style.removeProperty("--dx");
      drag.tile.style.removeProperty("--dy");
      drag.over?.classList.remove("ob-drop");
      drag=null;
    }
    function targetAt(e){
      const tile=document.elementFromPoint(e.clientX,e.clientY)?.closest(".ob-tile:enabled");
      return tile && tile.parentElement===field && tile!==drag.tile ? tile : null;
    }
    field.addEventListener("pointerdown",e=>{
      const tile=e.target.closest(".ob-tile:enabled");
      if(!tile||drag||!e.isPrimary||e.button!==0||pending.has(s.id)||field.inert)return;
      suppressClick=false;
      drag={id:e.pointerId,tile,x:e.clientX,y:e.clientY};
      tile.setPointerCapture(e.pointerId);
    });
    field.addEventListener("pointermove",e=>{
      if(e.pointerId!==drag?.id)return;
      if(!drag.moved && Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<9)return;
      drag.moved=true;
      drag.tile.classList.add("ob-drag");
      const tile=targetAt(e);
      games.snapPiece(drag.tile,tile,e.clientX-drag.x,e.clientY-drag.y);
      if(tile!==drag.over){
        drag.over?.classList.remove("ob-drop");
        drag.over=tile;
        tile?.classList.add("ob-drop");
      }
    });
    field.addEventListener("pointerup",e=>{
      if(e.pointerId!==drag?.id)return;
      const {tile,moved}=drag;
      const to=moved && targetAt(e);
      cancelDrag();
      if(!moved)return;
      suppressClick=true;
      if(!to||field.inert||pending.has(s.id))return;
      pick?.setAttribute("aria-pressed","false");
      pick=null;
      move({a:Number(tile.dataset.slot),b:Number(to.dataset.slot)});
    });
    for(const type of ["pointercancel","lostpointercapture"]){
      field.addEventListener(type,e=>{if(e.pointerId===drag?.id)cancelDrag();});
    }
    const instructions=t("Торкнися двох частин для обміну.","Tap two pieces to swap.");
    el(foot,"span","",instructions);
    const hint=el(foot,"button","ob-hint",t("Підказка","Hint"));
    hint.onclick=()=>{
      if(pending.has(s.id))return;
      const index=pick?Number(pick.dataset.slot):tiles.findIndex((v,i)=>v!==i);
      if(index<0)return;
      const target=tiles.indexOf(index);
      pick?.setAttribute("aria-pressed","false");
      pick=field.children[index];
      pick.setAttribute("aria-pressed","true");
      field.querySelectorAll(".ob-suggest").forEach(n=>n.classList.remove("ob-suggest"));
      for(const i of [index,target])field.children[i].classList.add("ob-suggest");
      foot.firstChild.textContent=t("Торкнися другої підсвіченої частини.","Tap the other highlighted piece.");
    };
    field.addEventListener("click",event=>{
      if(suppressClick && event.detail){
        suppressClick=false;
        event.stopPropagation();
        return;
      }
      if(!event.target.closest(".ob-tile"))return;
      foot.firstChild.textContent=instructions;
      field.querySelectorAll(".ob-suggest").forEach(n=>n.classList.remove("ob-suggest"));
    },true);
    const preview = el(foot,"button","ob-preview",t("Зразок","Preview"));
    preview.setAttribute("aria-pressed","false");
    preview.onclick = () => {
      const on = field.classList.toggle("ob-show");
      preview.setAttribute("aria-pressed",String(on));
      preview.textContent = on ? t("До гри","Play") : t("Зразок","Preview");
      field.inert = on;
      hint.disabled=on;
      if (on) field.style.backgroundImage = 'url("' + src + '")';
    };
  };

  // Stroke coordinates stay in the server's 0..255 space. Project them from
  // directly above for drawing; only the read-only inspection camera tilts.
  function relief(lines, angled) {
    if(!window.Orysa3D)return;
    const surface=document.createElement("canvas");
    const view=window.Orysa3D.scene(surface,{width:angled?12.1:10,elevation:angled?37:90,
      yaw:angled?-18:0,pixelWidth:640,pixelHeight:400,density:1});
    if(!view)return;
    const {box,cylinder,sphere}=view;
    if(angled)box(.06,-.46,.04,10.12,.05,6.37,"#211829");
    box(0,-.24,0,10.12,.32,6.37,"#995736",{edge:true,round:.09});
    box(0,-.09,0,10.08,.11,6.31,"#edbe81",{edge:true,round:.05,metal:.42});
    box(0,-.043,0,10,.086,6.25,"#fff9ef",{edge:true,round:.03});
    // A fine dot grid sets scale without obscuring pencil lines.
    for(let x=-9;x<=9;x++)for(let z=-5;z<=5;z++){
      box(x*.5,.001,z*.5,.032,.001,.032,"#bdb3ac");
    }
    lines.forEach(([player,points],layer)=>{
      const shade=player===0?"#2669b6":"#e84661";
      const material={rough:.24,metal:.14};
      const height=.061+layer*.009;
      let x,z;
      for(let i=0;i<points.length;i+=2){
        const u=10*(points[i]/255-.5),v=6.25*(points[i+1]/255-.5);
        if(i){
          const len=Math.hypot(u-x,v-z);
          if(!len)continue;
          cylinder((x+u)/2,height,(z+v)/2,.069,len+.017,shade,
            {...material,rx:90,ry:Math.atan2(u-x,v-z)*180/Math.PI});
        }
        sphere(u,height,v,.07,shade,material);
        x=u;z=v;
      }
    });
    if(view.draw())return surface;
  }

  games.sketch = (root, s, send) => {
    const {lines,turn,done} = s.board;
    const mine = !done && (turn === null || turn === s.me);
    const paper = el(root,"canvas","ob-paper");
    paper.width=768; paper.height=480;
    paper.setAttribute("aria-label",t("Спільний малюнок","Shared drawing"));
    const ctx=paper.getContext("2d");
    ctx.scale(768/255,480/255);
    function paint(player,points) {
      ctx.beginPath();
      ctx.strokeStyle=player===0?"#254579":"#ba404f";
      ctx.lineCap=ctx.lineJoin="round";
      ctx.lineWidth=3;
      ctx.moveTo(points[0],points[1]);
      for(let i=2;i<points.length;i+=2)ctx.lineTo(points[i],points[i+1]);
      if(points.length===2)ctx.lineTo(points[0]+.1,points[1]);
      ctx.stroke();
    }
    let id=null, points=[],angled=false,base;
    function repaint(){
      ctx.clearRect(0,0,256,256);
      if(base)ctx.drawImage(base,0,0,255,255);
      else for(const [player,line] of lines)paint(player,line);
    }
    const help=el(root,"div","ob-help");
    el(help,"span","",(done?t("Готово","Done"):mine?t("Твоя лінія","Your stroke"):
      t("Черга друга","Friend’s turn"))+" · "+lines.length+"/24");
    function render(){
      base=relief(lines,angled);
      repaint();
      paper.classList.toggle("ob-angled",angled);
      paper.style.touchAction=mine&&!angled?"none":"auto";
    }
    // Don't build models for folded drawings in old messages.
    if(root.hidden)root.parentElement.querySelector(".ob-fold").addEventListener("click",render,{once:true});
    else render();
    if(lines.length&&window.Orysa3D){
      const tilt=el(help,"button","ob-angle",t("Оглянути 3D","View in 3D"));
      tilt.setAttribute("aria-pressed","false");
      tilt.onclick=()=>{
        if(id!==null||pending.has(s.id))return;
        angled=!angled;
        tilt.setAttribute("aria-pressed",String(angled));
        tilt.textContent=angled?t("До полотна","Canvas"):t("Оглянути 3D","View in 3D");
        render();
      };
    }
    // Animate only on request. Replay saved vertices in order, at constant
    // speed along the paper, without rebuilding a 3D model for each frame.
    if(done&&lines.length){
      help.classList.add("ob-sketch-tools");
      const replay=el(help,"button","ob-retrace",t("Повтор","Replay"));
      const tilt=help.querySelector(".ob-angle");
      const paths=lines.map(([player,line])=>{
        const length=[0];
        for(let i=2;i<line.length;i+=2)length.push(length.at(-1)+
          Math.hypot(line[i]-line[i-2],(line[i+1]-line[i-1])*.625));
        return {player,line,length};
      });
      const travel=paths.reduce((n,p)=>n+p.length.at(-1),0);
      const speed=Math.max(.4,travel/6900);
      let frame=0;
      function stop(){
        cancelAnimationFrame(frame);frame=0;
        replay.textContent=t("Повтор","Replay");
        if(tilt)tilt.disabled=false;
        render();
      }
      replay.onclick=()=>{
        if(frame){stop();return;}
        const start=performance.now();
        const paperBase=relief([],false);
        if(tilt)tilt.disabled=true;
        paper.classList.remove("ob-angled");
        replay.textContent=t("Завершити","Finish");
        function draw(now){
          if(!paper.isConnected)return;
          if(document.hidden||root.hidden){stop();return;}
          ctx.clearRect(0,0,256,256);
          if(paperBase)ctx.drawImage(paperBase,0,0,255,255);
          let ms=now-start;
          for(const {player,line,length} of paths){
            const duration=length.at(-1)/speed;
            if(ms>=duration){
              paint(player,line);ms-=duration+95;
              if(ms>=0)continue;
            }else{
              const d=ms*speed,j=length.findIndex(n=>n>d);
              if(j<1)paint(player,line);
              else{
                const k=(d-length[j-1])/(length[j]-length[j-1]);
                const part=line.slice(0,2*j);
                part.push(part.at(-2)*(1-k)+line[2*j]*k,part.at(-1)*(1-k)+line[2*j+1]*k);
                paint(player,part);
              }
            }
            frame=requestAnimationFrame(draw);return;
          }
          stop();
        }
        frame=requestAnimationFrame(draw);
      };
    }
    if(!mine)return;
    // The draft is local to this turn. Submit a single ordinary stroke so
    // previous clients, replays and multiplayer limits need no new protocol.
    games.tapButtons?.(help);
    const status=help.querySelector("span"), original=status.textContent;
    const tilt=help.querySelector(".ob-angle");
    const mode=el(help,"button","ob-nodes",t("Точки","Points"));
    const undo=el(help,"button","ob-undo","↶");
    const redo=el(help,"button","ob-redo","↷"),undone=[];
    redo.setAttribute("aria-label",t("Повернути точку","Redo point"));
    const commit=el(help,"button","ob-commit",t("Готово","Done"));
    undo.setAttribute("aria-label",t("Прибрати останню точку","Undo last point"));
    status.setAttribute("role","status");
    let nodes=null;
    // At most 16 anchors, four samples per segment, 61 of 64 allowed vertices.
    function curve(){
      const result=nodes[0].slice();
      const sample=x=>Math.min(255,Math.max(0,Math.round(x)));
      for(let i=1;i<nodes.length;i++){
        const b=nodes[i-1],c=nodes[i],a=nodes[i-2]||b,d=nodes[i+1]||c;
        for(let k=1;k<=4;k++){
          const u=k/4,v=1-u;
          for(let j=0;j<2;j++){
            const x=b[j],y=c[j];
            result.push(sample(x*v*v*(1+2*u)+y*u*u*(1+2*v)+
              .5*u*v*((y-a[j])*v+(x-d[j])*u)));
          }
        }
      }
      return result;
    }
    function showDraft(){
      const active=!!nodes;
      mode.setAttribute("aria-pressed",String(active));
      redo.hidden=undo.hidden=commit.hidden=!active;
      redo.disabled=!undone.length;
      undo.disabled=commit.disabled=!nodes?.length;
      if(tilt)tilt.disabled=active;
      status.textContent=!active?original:nodes.length?
        t("Точки ","Points ")+nodes.length+"/16":t("Познач вигин дотиками","Tap to shape a curve");
      repaint();
      if(!nodes?.length)return;
      paint(s.me,curve());
      ctx.save();
      ctx.setTransform(1,0,0,1,0,0);
      for(const [x,y] of nodes){
        ctx.beginPath();ctx.arc(x*paper.width/255,y*paper.height/255,8,0,Math.PI*2);
        ctx.fillStyle=x===nodes.at(-1)[0]&&y===nodes.at(-1)[1]?"#ffcb5d":"#fff";
        ctx.fill();ctx.lineWidth=4;ctx.strokeStyle="#186f74";ctx.stroke();
      }
      ctx.restore();
    }
    mode.setAttribute("aria-pressed","false");
    redo.hidden=undo.hidden=commit.hidden=true;
    mode.onclick=()=>{
      if(id!==null||pending.has(s.id))return;
      if(angled)tilt.click();
      nodes=nodes?null:[];
      undone.length=0;
      showDraft();
    };
    undo.onclick=()=>{
      if(nodes?.length&&id===null){undone.push(nodes.pop());showDraft();}
    };
    redo.onclick=()=>{
      if(nodes&&undone.length&&id===null){nodes.push(undone.pop());showDraft();}
    };
    commit.onclick=()=>{
      if(!nodes?.length||id!==null||pending.has(s.id))return;
      const stroke=curve();
      undone.length=0;
      nodes=[];showDraft();paint(s.me,stroke);send({points:stroke});
    };
    function add(e,immediate=true){
      const rect=paper.getBoundingClientRect();
      const unit=n=>Math.max(0,Math.min(255,Math.round(255*n)));
      const x=unit((e.clientX-rect.left)/rect.width),y=unit((e.clientY-rect.top)/rect.height);
      if(x===points.at(-2)&&y===points.at(-1)){
        if(immediate){repaint();paint(s.me,points);}
        return;
      }
      // Keep corners when simplifying a long finger stroke to 64 vertices.
      // Merge the point with the smallest triangle instead of repeatedly
      // decimating the oldest half of the line.
      if(points.length>=128){
        let best=Infinity,index=2;
        for(let i=2;i<points.length-2;i+=2){
          const a=points[i]-points[i-2],b=points[i+1]-points[i-1];
          const c=points[i+2]-points[i],d=points[i+3]-points[i+1];
          const cost=Math.abs(a*d-b*c)+Math.max(0,-a*c-b*d)+.002*(a*a+b*b+c*c+d*d);
          if(cost<best){best=cost;index=i;}
        }
        points.splice(index,2);
      }
      points.push(x,y);
      if(!immediate)return;
      repaint();
      paint(s.me,points);
    }
    paper.onpointerdown=e=>{
      if(angled||id!==null||e.isPrimary===false||e.button!==0||pending.has(s.id))return;
      id=e.pointerId; paper.setPointerCapture(id); points=[];
      if(!nodes)add(e);
    };
    paper.onpointermove=e=>{
      if(e.pointerId!==id||nodes)return;
      for(const sample of e.getCoalescedEvents?.()||[])add(sample,false);
      add(e);
    };
    paper.onpointercancel=paper.onlostpointercapture=e=>{
      if(e.pointerId!==id)return;
      id=null;showDraft();
    };
    paper.onpointerup=e=>{
      if(e.pointerId!==id)return;
      id=null;
      if(nodes){
        const rect=paper.getBoundingClientRect();
        if(e.clientX<rect.left||e.clientY<rect.top||e.clientX>rect.right||e.clientY>rect.bottom)return;
        add(e,false);
        if(nodes.length<16&&(!nodes.length||nodes.at(-1).some((v,i)=>v!==points[i]))){
          nodes.push(points);undone.length=0;
        }
        showDraft();return;
      }
      add(e);send({points});
    };
  };
  // Keep only the round id for a shot interrupted by a reload. Recovery
  // uses the same authenticated solo-open endpoint, never submits it twice.
  const pendingDrill=box.dataset.catUser?"orysa:pool:pending:"+box.dataset.catUser+":"+path:null;
  function interrupted(){
    try{
      const id=Number(pendingDrill&&sessionStorage.getItem(pendingDrill));
      return Number.isSafeInteger(id)&&id<0?id:null;
    }catch{return null;}
  }
  function forgetShot(id){
    try{if(interrupted()===id)sessionStorage.removeItem(pendingDrill);}catch{}
  }
  function practice(s,attempt){
    if(blocked||!box.isConnected)return;
    let busy=false;
    const drill=s.game==="pool"&&s.board.mode==="drill";
    function receive(board){
      if(blocked)return;
      if(arena.isOpen(s.id))practice(board);
      else if(drill&&board.status==="complete")games.poolClub.record(board.board.drill);
      if(drill)forgetShot(s.id);
    }
    async function play(action,move){
      if(busy||blocked||!arena.isOpen(s.id))return;
      busy=true;
      try{
        if(drill&&pendingDrill){
          try{sessionStorage.setItem(pendingDrill,String(s.id));}catch{}
        }
        const next=await request({action,id:s.id,revision:s.revision,move});
        receive(next.board);
      }catch(error){
        if(blocked||!arena.isOpen(s.id))return;
        if([401,403,423].includes(error.status))return clear();
        try{
          const current=await request({action:"solo-open",id:s.id});
          receive(current.board);
        }catch{arena.error(s.id,t("Відкрий гру заново.","Open a new game."));}
      }finally{busy=false;}
    }
    async function startDrill(level){
      if(busy||blocked||!arena.isOpen(s.id))return;
      busy=true;
      try{
        const next=await request({action:"solo",game:"pool",options:{mode:"drill",level}});
        if(!blocked&&arena.isOpen(s.id))practice(next.board,level===s.board.drill.level?s.board.last:null);
      }catch(error){
        if([401,403,423].includes(error.status))return clear();
        arena.error(s.id,t("Не вдалося відкрити вправу. Спробуй ще раз.","Could not start the drill. Try again."));
      }finally{busy=false;}
    }
    const entry={s,startDrill,attempt,move:data=>play("solo-move",data),full:big(s)||s.game==="puzzle",
      summary:summary(s),label:labels[s.game],ready:myMove(s)};
    arena.practice(entry);
    if(s.bot){
      const frames=s.board.last?.frames;
      const wait=frames?450+1000*frames.at(-1)[0]/144:560;
      // A slowed-down shot can outlast the normal delay. Never interrupt
      // its last impacts or send a stale bot turn after closing the table.
      setTimeout(async()=>{
        if(s.game==="pool"){
          await entry.stage?.sport?.settled();
          if(!entry.stage?.isConnected)return;
        }
        play("solo-bot");
      },wait);
    }
  }
  let flightId=0;
  // Derive every level from medal records. There is no independent XP
  // counter to increment twice on rematches or when reopening a result.
  function collection(body,featured,buttons){
    const panel=el(body,"details","ob-collection");
    featured.before(panel);
    const summary=el(panel,"summary","ob-collection-head");
    const seal=el(summary,"strong","ob-seal");
    const caption=el(summary,"span","ob-collection-copy");
    const rank=el(caption,"strong","");
    const bar=el(caption,"span","ob-rank-track");
    const fill=el(bar,"span","");
    const total=el(summary,"span","ob-rank-count");
    el(panel,"p","",t("Кожні 6 медалей дають рівень. Прогрес зберігається в цьому браузері.",
      "Earn a level every 6 medals. Progress is saved in this browser."));
    const list=el(panel,"div","ob-collection-list");
    const rows=[];
    for(const [key,btn] of buttons){
      const row=el(list,"button","ob-goal");
      const marks=el(row,"span","ob-marks");
      marks.setAttribute("aria-hidden","true");
      for(let i=0;i<3;i++)el(marks,"i","");
      const copy=el(row,"span","ob-goal-copy");
      el(copy,"strong","",btn.querySelector("strong").textContent);
      const task=el(copy,"small","");
      row.onclick=()=>btn.click();
      rows.push({key,row,task});
    }
    games.refreshCollection=()=>{
      if(!panel.isConnected)return;
      let earned=0;
      for(const {key,row,task} of rows){
        const medal=arena.best(key);
        row.dataset.medals=medal;
        task.textContent=arena.goal(key);
        earned+=medal;
      }
      const limit=rows.length*3,level=1+Math.floor(earned/6);
      rank.textContent=t("Мої нагороди · Рівень ","My medals · Level ")+level;
      seal.textContent=level;
      total.textContent=earned+" / "+limit;
      fill.style.width=(earned===limit?100:earned%6*100/6)+"%";
    };
    games.refreshCollection();
  }
  games.offer = ({hub,body,view,warning,grid},restart) => {
    function setup(game) {
      const [title, desc] = labels[game];
      view("board",title);
      const options = game==="tower"?{quick:true}:["tennis","hockey"].includes(game)?{live:true}:{};
      const intro=el(body,"div","ob-intro");
      intro.dataset.activityArt=game;
      const cover=el(intro,"span","ob-cover");
      if(window.Orysa3D)window.Orysa3D.miniature(cover,game);
      else cover.innerHTML=artwork(game);
      el(intro,"strong","",desc);
      const club=options.live&&window.OrysaSports?.club;
      let soloSettings;
      if(club){
        intro.remove();
        soloSettings=club.menu({body,game,el,t,canInvite:!!grid&&!hall&&!grid.classList.contains("practice-list")});
      }
      let poolTabs;
      if(game==="pool"){
        const tabs=el(body,"div","pc-tabs");
        const match=el(tabs,"button","",t("Матч","Match"));
        const academy=el(tabs,"button","",t("Академія · 30","Academy · 30"));
        const table=el(body,"div","pc-match");
        const training=el(body,"div","pc-training");
        const modes=el(table,"div","pool-modes");
        const rules=el(table,"p","arena-guide");
        const mission=el(table,"p","arena-mission");
        const choices=[
          ["quick",t("Швидка","Quick"),t("7 куль · до 4","7 balls · first to 4")],
          ["eight",t("Пул · 8","8-ball"),t("Суцільні та смугасті","Solids and stripes")],
          ["nine",t("Пул · 9","9-ball"),t("Від найменшої до 9","Lowest first, 9 wins")],
          ["pyramid",t("Піраміда","Pyramid"),t("Червоний биток · до 8","Red cue ball · first to 8")],
          ["free",t("Вільна піраміда","Free pyramid"),t("Будь-який биток після розбою · до 8","Any cue ball after the break · first to 8")]
        ];
        for(const [mode,name,detail] of choices){
          const button=el(modes,"button","pool-mode",name);
          button.dataset.mode=mode;
          button.onclick=()=>{
            options.mode=mode;
            mission.textContent=t("Соло · ","Solo · ")+arena.goal(game,mode);
            for(const item of modes.children)item.setAttribute("aria-pressed",String(item===button));
            intro.querySelector("strong").textContent=detail;
            rules.textContent=arena.rules[mode==="quick"?"pool":mode];
          };
        }
        modes.firstElementChild.click();
        poolTabs=(buttons,solo,submit)=>{
          let level=1;
          const single=!submit.isConnected||!submit.parentNode;
          const label=solo.textContent;
          const switchMode=drill=>{
            if(opening)return;
            match.setAttribute("aria-pressed",String(!drill));
            academy.setAttribute("aria-pressed",String(drill));
            training.hidden=!drill;
            table.hidden=drill;
            intro.hidden=drill;
            submit.hidden=drill;
            buttons.classList.toggle("ob-just-solo",single||drill);
            if(drill){
              options.mode="drill";
              options.level=level;
              solo.textContent=t("Почати вправу ","Start drill ")+level;
            }else{
              delete options.level;
              modes.querySelector('[aria-pressed=true]').click();
              solo.textContent=label;
            }
          };
          match.onclick=()=>switchMode(false);
          academy.onclick=()=>switchMode(true);
          games.poolClub.academy(training,el,t,n=>{
            level=n;
            if(options.mode==="drill")switchMode(true);
          });
          const recovery=interrupted();
          if(recovery){
            const resume=el(training,"button","pc-resume",t("Відновити перервану вправу","Resume interrupted drill"));
            resume.onclick=async()=>{
              if(opening||blocked)return;
              opening=resume.disabled=true;
              try{
                const res=await request({action:"solo-open",id:recovery});
                if(blocked||!hub.open||!resume.isConnected)return;
                if(res.board?.game!=="pool"||!res.board.board?.drill)throw new Error();
                hub.close();practice(res.board);forgetShot(recovery);
              }catch(err){
                if(err.status===409){forgetShot(recovery);resume.remove();}
                if([401,403,423].includes(err.status))return clear();
                warning.textContent=err.status===409?t("Час вправи минув.","Drill expired."):failed;
              }finally{opening=resume.disabled=false;}
            };
          }
          switchMode(false);
        };
      }else if(!club&&arena.rules[game])el(body,"p","arena-guide",arena.rules[game]);
      const objective=game!=="pool"&&!club&&arena.goal?.(game);
      if(objective)el(body,"p","arena-mission",t("Соло · ","Solo · ")+objective);
      const filter = new URLSearchParams(location.search);
      if (box.dataset.around || filter.get("q") || filter.get("before") || filter.get("saved")==="1") {
        const link = el(body,"a","pair-external",t("Відкрити поточну розмову","Open current chat"));
        link.href = "/messages/"+encodeURIComponent(box.dataset.pollUser);
        return;
      }
      const existing = [...known.values()].find(s=>s.game===game && s.status==="active" && s.until>Date.now());
      const puzzle=game==="puzzle" ?
        games.puzzleOptions({body,options,hub,box,deleted,images,photoURL,t,warning,existing}) : null;
      const buttons=el(body,"div","ob-starts");
      const solo=el(buttons,"button","ob-solo",t("Грати самому","Play solo"));
      const submit = el(buttons,"button","pair-primary ob-start",existing ? t("Повернутися до гри","Resume game") :
        t("Запросити в чаті","Invite in chat"));
      if(hall||grid?.classList.contains("practice-list")){
        submit.remove();buttons.classList.add("ob-just-solo");
        solo.textContent=t("Почати гру","Start game");
      }
      poolTabs?.(buttons,solo,submit);
      let attempt;
      solo.onclick=async()=>{
        if(opening||blocked||puzzle&&!puzzle.ready(true))return;
        opening=solo.disabled=true;
        try{
          const res=await request({action:"solo",game,options:soloSettings?{...options,...soloSettings()}:options});
          if(blocked||!hub.open||!solo.isConnected)return;
          puzzle?.bind(res.board.id);
          hub.close();
          practice(res.board);
        }catch(err){warning.textContent=err.rejected?err.message:failed;}
        finally{opening=solo.disabled=false;}
      };
      submit.onclick = async () => {
        if (options.mode==="drill" || opening || blocked || deleted.has(options.photo)||puzzle&&!puzzle.ready(false)) return;
        const key = JSON.stringify(options);
        if (attempt?.key !== key) attempt = {key,id:newMessageId()};
        opening = submit.disabled = true;
        try {
          let res = await request({action:"invite",game,options,client_message_id:attempt.id});
          if (res.replayed) res = await request({action:"open",id:res.id});
          if (blocked || !box.isConnected) return;
          const foreground=submit.isConnected&&hub.open;
          if (foreground) hub.close();
          const row = document.getElementById("msg-"+res.board.id);
          if (row) {
            remember(res.board);
            const fold = row.querySelector('.ob-fold[aria-expanded="false"]');
            fold?.click();
            row.scrollIntoView({block:"center"});
          } else if (!res.created && res.board.id <= Number(box.dataset.lastId)) {
            // The previous round is older than the loaded message window.
            const card = el(box,"div","bubble-row ob-resume");
            card.id = "msg-" + res.board.id;
            el(el(card,"div","bubble"),"p","",title);
            remember(res.board);
            card.scrollIntoView({block:"center"});
          } else {
            box.dispatchEvent(new CustomEvent("chatattachment",{detail:res.board.id}));
          }
          if(foreground&&big(res.board))arena.expect(res.board.id);
        } catch (err) {
          if (submit.isConnected) warning.textContent = err.rejected ? err.message : failed;
        } finally { opening = submit.disabled = false; }
      };
    }
    if(restart&&Object.hasOwn(labels,restart))return setup(restart);
    const featured=el(body,"div","sky-features");
    grid.before(featured);
    const flight=el(featured,"button","sky-feature sky-flight");
    flight.dataset.catPlay="catapult";
    games.flightArt?.(flight);
    el(flight,"strong","",t("Політ Місо","Miso in Flight"));
    el(flight,"small","",t("60 рівнів","60 levels"));
    flight.onclick=()=>{
      if(!games.catapult||blocked||!hub.open)return;
      hub.close();
      const s={id:--flightId,game:"catapult",solo:true,status:"active",me:0,revision:0,board:{}};
      arena.practice({s,full:true,ready:true,label:[flight.querySelector("strong").textContent],summary:"",move(){}});
    };
    const sky=el(featured,"button","sky-feature sky-battle");
    sky.dataset.catPlay="sky";
    window.Orysa3D?.miniature(el(sky,"span",""),"sky");
    el(sky,"strong","",labels.sky[0]);
    el(sky,"small","",hall?t("3 на 3 · бот","3 vs 3 · bot"):t("3 на 3 · удвох","3 vs 3 · duel"));
    sky.onclick=()=>{
      const match=[...known.values()].find(s=>s.game==="sky"&&s.status==="active"&&s.board&&s.until>Date.now()&&box.contains(document.getElementById("msg-"+s.id)));
      if(match&&!grid.classList.contains("practice-list"))resume(match,hub);else setup("sky");
    };
    if(hall){
      const care=el(featured,"a","sky-care",t("Догляд за Місо","Care for Miso")+"  ›");
      care.href="/me?tab=world&pet=miso";
    }
    const garden=el(featured,"button","sky-care",t("🎋 Бамбуковий сад · Соло","🎋 Bamboo Garden · Solo"));
    garden.onclick=bambooGarden;
    const shelf=el(body,"div","ob-resume-list");
    grid.before(shelf);
    const entries=new Map();
    grid.addEventListener("click",event=>{
      const activity=event.target.closest("[data-activity]")?.dataset.activity;
      if(!grid.classList.contains("practice-list")||!games.practiceOther||!["four","duel"].includes(activity))return;
      event.stopPropagation();hub.close();games.practiceOther(activity,t);
    },true);
    const soloMenu=el(body,"button","ob-practice-menu",t("Грати самому","Play solo"));
    if(hall)soloMenu.remove();else grid.before(soloMenu);
    soloMenu.setAttribute("aria-pressed","false");
    soloMenu.onclick=()=>{
      const on=soloMenu.getAttribute("aria-pressed")!=="true";
      soloMenu.setAttribute("aria-pressed",String(on));
      soloMenu.textContent=on?t("← Ігри удвох","← Two players"):t("Грати самому","Play solo");
      grid.classList.toggle("practice-list",on);
      sky.querySelector("small").textContent=on?t("3 на 3 · бот","3 vs 3 · bot"):t("3 на 3 · удвох","3 vs 3 · duel");
      shelf.hidden=on;
    };
    for(const game of [...extended,"puzzle","race","fleet","detective","sketch","durak","deberts"]){
      const [name,desc]=labels[game];
      const btn=el(grid,"button","pair-card ob-entry");
      btn.dataset.activity=btn.dataset.activityArt=game;
      btn.title=desc;
      const illustration=el(btn,"span","pair-art");
      if(window.Orysa3D)window.Orysa3D.miniature(illustration,game);
      else illustration.innerHTML=artwork(game);
      el(btn,"strong","",name);
      if(game==="pool")el(btn,"small","",desc);
      btn.onclick=()=>{
        const open=[...known.values()].find(s=>s.game===game && s.status==="active" && s.board &&
          s.until>Date.now() && box.contains(document.getElementById("msg-"+s.id)));
        if(open&&!grid.classList.contains("practice-list"))resume(open,hub);else setup(game);
      };
      entries.set(game,btn);
    }
    // Keep keyboard order consistent with the visual order of the shelf.
    grid.prepend(...extended.map(game=>entries.get(game)));
    if(hall){
      const buttons=new Map(entries);
      buttons.set("catapult",flight);
      buttons.set("sky",sky);
      for(const key of ["four","duel"])buttons.set(key,grid.querySelector('[data-activity="'+key+'"]'));
      collection(body,featured,buttons);
    }
    let stamp=null;
    paintShelf=rounds=>{
      if(!shelf.isConnected)return;
      const next=rounds.map(s=>s.id+"."+s.revision).join(",");
      if(next===stamp)return;
      stamp=next;shelf.replaceChildren();
      for(const [name,btn] of entries){
        const state=rounds.find(s=>s.game===name);
        btn.classList.toggle("ob-ready",!!state&&myMove(state));
        btn.setAttribute("aria-label",labels[name][0]+", "+(state?summary(state):labels[name][1]));
      }
      for(const s of rounds){
        const btn=el(shelf,"button","ob-resume-btn");
        btn.dataset.ready=String(myMove(s));
        el(btn,"strong","",labels[s.game][0]);
        el(btn,"small","",summary(s)+" ›");
        btn.onclick=()=>resume(s,hub);
      }
    };
    refreshShelf();
  };
  box.addEventListener("chatupdate",({detail}) => (detail.board_cards || []).forEach(s => remember(s)));
  box.addEventListener("messagechange",({detail}) => {
    if (!detail.deleted) return;
    arena.close(detail.id);
    deleted.add(detail.id);
    known.delete(detail.id);
    refreshShelf();
    for (const state of known.values()) if (state.board?.photo === detail.id) remember(state,true);
    for (const img of document.querySelectorAll('.ob-choice img[src="/attach/'+detail.id+'"]')) {
      if (img.parentElement.getAttribute("aria-pressed")==="true") img.closest(".ob-images").firstChild.click();
      img.parentElement.remove();
    }
  });
  function clear() {
    blocked = true;
    arena.clear();
    known.clear();
    refreshShelf();
    paintShelf=()=>{};
    box.querySelectorAll(".ob-panel").forEach(p=>p.remove());
    document.querySelectorAll(".ob-images").forEach(el=>el.remove());
  }
  box.addEventListener("chatdenied",clear);
  document.addEventListener("orysa:chat-locked",clear);
  window.addEventListener("orysa:depart",clear);
  if(hall){
    const hub=box,body=hub.querySelector(".practice-body"),warning=hub.querySelector(".pair-warning");
    const back=hub.querySelector("a"),title=hub.querySelector("h1");
    const view=(key,label)=>{
      title.textContent=label;warning.textContent="";
      body.replaceChildren();
      back.setAttribute("aria-label",key==="home"?t("Чати","Chats"):t("Ігри","Games"));
      back.onclick=key==="home"?null:event=>{event.preventDefault();home();};
      window.scrollTo(0,0);
    };
    function home(){
      view("home",t("Грати самому","Play solo"));
      const grid=el(body,"div","pair-grid practice-list");
      for(const [key,name] of [["four",t("Чотири в ряд","Four in a row")],["duel",t("Рикошет","Ricochet")]]){
        const btn=el(grid,"button","pair-card");btn.dataset.activity=key;
        const art=el(btn,"span","pair-art");
        window.Orysa3D?.miniature(art,key);
        el(btn,"strong","",name);
      }
      games.offer({hub,body,view,warning,grid});
    }
    hub.open=true;hub.close=home;
    games.restart=game=>{
      if(game==="four"||game==="duel")return games.practiceOther(game,t);
      games.offer({hub,body,view,warning},game);
    };
    home();
  }
  JSON.parse(box.dataset.boardCards || "[]").forEach(s=>remember(s));
  delete box.dataset.boardCards;
})();
