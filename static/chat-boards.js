// Boards belong to real message IDs. The media session and draft stay mounted.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const games = window.OrysaBoards;
  if (!box || !games || document.querySelector('[data-face="assistant"].chat-face')) return;
  const path = "/messages/" + encodeURIComponent(box.dataset.pollUser) + "/board";
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const arena=games.arena;
  const extended=["pool","hockey","tennis","tower","penalty"];
  const labels = {
    pool: [t("Більярд","Pool"), t("Забий 4 із 7 куль","Pot 4 of 7 balls")],
    hockey: [t("Аерохокей","Air hockey"), t("До 3 голів","First to 3 goals")],
    tennis: [t("Настільний теніс","Table tennis"), t("До 3 очок","First to 3 points")],
    tower: [t("Вежа маяка","Beacon House"), t("По 6 поверхів","6 drops each")],
    penalty: [t("Пенальті","Penalty kicks"), t("По 5 ударів","5 kicks each")],
    puzzle: [t("Пазл","Puzzle"), t("Зберіть фото вдвох","Solve a photo together")],
    sketch: [t("Домалюй","Draw together"),t("24 лінії по черзі","Take turns drawing 24 strokes")],
    fleet: [t("Морський бій","Sea battle"), t("4 кораблі · поле 6 × 6","4 ships · 6 × 6")],
    durak: [t("Дурень","Durak"), t("Підкидний · 36 карт","Throw-in · 36 cards")],
    deberts: [t("Деберц","Deberts"), t("9 взяток · без торгу","9 tricks · no bidding")],
    race: [t("Мініперегони","Mini race"), t("6 секторів · оберіть маневр","6 sections · pick a manoeuvre")],
    detective: [t("Детектив","Detective"), t("Одна справа · різні підказки","One case · different clues")]
  };
  // Local artwork for the nine-game shelf. No user content in SVG markup.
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
    if(s.game==="fleet")return b.turn;
    if(s.game==="race"||s.game==="detective"||s.game==="penalty")return b.pick===null;
    return s.game==="puzzle"||b.turn===null||b.turn===s.me;
  }
  function summary(s){
    const b=s.board;
    if(s.status==="active"){
      if(s.game==="puzzle")return t("Збираємо разом","Solve together");
      if(s.game==="race"||s.game==="detective"||s.game==="penalty")return myMove(s)?t("Твій вибір","Your pick"):t("Вибір прийнято","Pick saved");
      return myMove(s)?t("Твій хід","Your turn"):t("Хід друга","Their turn");
    }
    if(s.game==="sketch")return t("Малюнок готовий","Drawing complete");
    if(s.game==="puzzle")return t("Зібрано разом","Solved together");
    if(s.game==="detective")return b.lives?t("Справу розкрито","Case solved"):t("Спроби вичерпано","Out of tries");
    const result=s.game==="race"?b.scores[s.me]-b.scores[1-s.me]:b.winner==null?0:b.winner===s.me?1:-1;
    return result===0?t("Нічия","Draw"):result>0?t("Твоя перемога","You won"):t("Перемога друга","They won");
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
    if(extended.includes(s.game))return arena.expect(s.id);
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
      const scores=s.game==="race"||extended.includes(s.game)?s.board.scores:s.game==="deberts"?s.board.score:null;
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
    const full=extended.includes(s.game);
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
      drag.tile.style.setProperty("--dx",e.clientX-drag.x+"px");
      drag.tile.style.setProperty("--dy",e.clientY-drag.y+"px");
      const tile=targetAt(e);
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
    const instructions=t("Перетягни фрагмент або торкнися двох.","Drag a piece or tap two to swap.");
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
    if(!mine)return;
    function add(e){
      const rect=paper.getBoundingClientRect();
      const unit=n=>Math.max(0,Math.min(255,Math.round(255*n)));
      const x=unit((e.clientX-rect.left)/rect.width),y=unit((e.clientY-rect.top)/rect.height);
      if(x===points.at(-2)&&y===points.at(-1))return;
      if(points.length>=128)points=points.filter((_,i)=>i%4<2);
      points.push(x,y);
      repaint();
      paint(s.me,points);
    }
    paper.onpointerdown=e=>{
      if(angled||id!==null||e.button!==0||pending.has(s.id))return;
      id=e.pointerId; paper.setPointerCapture(id); points=[]; add(e);
    };
    paper.onpointermove=e=>{if(e.pointerId===id)add(e);};
    paper.onpointercancel=paper.onlostpointercapture=e=>{
      if(e.pointerId!==id)return;
      id=null;repaint();
    };
    paper.onpointerup=e=>{
      if(e.pointerId!==id)return;
      add(e);id=null;send({points});
    };
  };
  games.offer = ({hub,body,view,warning,grid},restart) => {
    function setup(game) {
      const [title, desc] = labels[game];
      view("board",title);
      const options = {};
      const intro=el(body,"div","ob-intro");
      intro.dataset.activityArt=game;
      const cover=el(intro,"span","ob-cover");
      if(window.Orysa3D)window.Orysa3D.miniature(cover,game);
      else cover.innerHTML=artwork(game);
      el(intro,"strong","",desc);
      if(arena.rules[game])el(body,"p","arena-guide",arena.rules[game]);
      const filter = new URLSearchParams(location.search);
      if (box.dataset.around || filter.get("q") || filter.get("before") || filter.get("saved")==="1") {
        const link = el(body,"a","pair-external",t("Відкрити поточну розмову","Open current chat"));
        link.href = "/messages/"+encodeURIComponent(box.dataset.pollUser);
        return;
      }
      const existing = [...known.values()].find(s=>s.game===game && s.status==="active" && s.until>Date.now());
      if (game === "puzzle" && !existing) {
        const strip = el(body,"div","ob-images");
        const choices = Object.keys(images).map(image=>({image}));
        for (const img of [...box.querySelectorAll(".mine img.chat-photo")].reverse().slice(0,6)) {
          const id = Number(img.getAttribute("src")?.match(/^\/attach\/(\d+)$/)?.[1]);
          if (id && !deleted.has(id)) choices.push({image:"photo",photo:id});
        }
        for (const item of choices) {
          const btn = el(strip,"button","ob-choice");
          const image = el(btn,"img","");
          image.alt = ({journey:t("На заході сонця","Sunset"),loft:t("Лофт","Loft"),moon:t("Чотири образи Місо","Miso’s four looks")})[item.image] ||
            t("Фото з чату ","Chat photo ") + (strip.childElementCount - 3);
          image.src = photoURL(item);
          btn.onclick = () => {
            for (const choice of strip.children) choice.setAttribute("aria-pressed", String(btn === choice));
            delete options.photo;
            Object.assign(options,item);
          };
        }
        strip.firstChild.click();
        const sizes = el(body,"div","ob-sizes");
        for (const n of [3,4]) {
          const button = el(sizes,"button","",n+" × "+n);
          button.onclick = () => {
            options.size = n;
            for (const b of sizes.children) b.setAttribute("aria-pressed",String(button === b));
          };
        }
        sizes.firstChild.click();
        el(body,"p","pair-help",choices.length > 3 ?
          t("Проведи вбік, щоб вибрати своє фото з чату.","Swipe to pick a photo you sent in this chat.") :
          t("Щоб зіграти зі своїм фото, спочатку надішли його в цей чат.","Send a photo here first to use it in a puzzle."));
      }
      const submit = el(body,"button","pair-primary ob-start",existing ? t("Повернутися до гри","Resume game") :
        t("Запросити в чаті","Invite in chat"));
      let attempt;
      submit.onclick = async () => {
        if (opening || blocked || deleted.has(options.photo)) return;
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
          if(foreground&&extended.includes(game))arena.expect(res.board.id);
        } catch (err) {
          if (submit.isConnected) warning.textContent = err.rejected ? err.message : failed;
        } finally { opening = submit.disabled = false; }
      };
    }
    if(restart&&Object.hasOwn(labels,restart))return setup(restart);
    const shelf=el(body,"div","ob-resume-list");
    grid.before(shelf);
    const entries=new Map();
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
        if(open)resume(open,hub);else setup(game);
      };
      entries.set(game,btn);
    }
    // Keep keyboard order consistent with the visual order of the shelf.
    grid.prepend(...extended.map(game=>entries.get(game)));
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
  JSON.parse(box.dataset.boardCards || "[]").forEach(s=>remember(s));
  delete box.dataset.boardCards;
})();
