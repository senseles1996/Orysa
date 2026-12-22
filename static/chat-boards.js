// Boards belong to real message IDs. The media session and draft stay mounted.
(() => {
  "use strict";
  const box = document.querySelector(".direct-chat .conversation[data-poll-user]");
  const games = window.OrysaBoards;
  if (!box || !games || document.querySelector('[data-face="assistant"].chat-face')) return;
  const path = "/messages/" + encodeURIComponent(box.dataset.pollUser) + "/board";
  const t = (uk, en) => document.documentElement.lang === "uk" ? uk : en;
  const labels = {
    puzzle: [t("Пазл","Puzzle"), t("Зберіть фото вдвох","Solve a photo together")],
    sketch: [t("Домалюй","Draw together"),t("24 лінії по черзі","Take turns drawing 24 strokes")],
    fleet: [t("Морський бій","Sea battle"), t("4 кораблі · поле 6 × 6","4 ships · 6 × 6")],
    durak: [t("Дурень","Durak"), t("Підкидний · 36 карт","Throw-in · 36 cards")],
    deberts: [t("Деберц","Deberts"), t("9 взяток · без торгу","9 tricks · no bidding")],
    race: [t("Мініперегони","Mini race"), t("6 секторів · оберіть маневр","6 sections · pick a manoeuvre")],
    detective: [t("Детектив","Detective"), t("Одна справа · різні підказки","One case · different clues")]
  };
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
    if(s.game==="race"||s.game==="detective")return b.pick===null;
    return s.game==="puzzle"||b.turn===null||b.turn===s.me;
  }
  function summary(s){
    const b=s.board;
    if(s.status==="active"){
      if(s.game==="puzzle")return t("Збираємо разом","Solve together");
      if(s.game==="race"||s.game==="detective")return myMove(s)?t("Твій вибір","Your pick"):t("Вибір прийнято","Pick saved");
      return myMove(s)?t("Твій хід","Your turn"):t("Хід друга","Their turn");
    }
    if(s.game==="sketch")return t("Малюнок готовий","Drawing complete");
    if(s.game==="puzzle")return t("Зібрано разом","Solved together");
    if(s.game==="detective")return b.lives?t("Справу розкрито","Case solved"):t("Спроби вичерпано","Out of tries");
    const result=s.game==="race"?b.scores[s.me]-b.scores[1-s.me]:b.winner==null?0:b.winner===s.me?1:-1;
    return result===0?t("Нічия","Draw"):result>0?t("Твоя перемога","You won"):t("Перемога друга","They won");
  }
  let refreshShelf=()=>{};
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
      const scores=s.game==="race"?s.board.scores:s.game==="deberts"?s.board.score:null;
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
    collapse(folded);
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
            hint.textContent = t("Поле оновлено. Повтори хід.","Board updated. Try your move again.");
        } catch {
          note.textContent = failed;
          box.dispatchEvent(new Event("chatrecovered"));
        }
      } finally {
        pending.delete(s.id);
        panel.removeAttribute("aria-busy");
      }
    }
    games[s.game](body, s, move => send("move", move), t);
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
      const crop = el(tile,"img","ob-crop");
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
    el(foot,"span","",t("Поміняй дві частини місцями.","Tap two pieces to swap them."));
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
      if(!event.target.closest(".ob-tile"))return;
      foot.firstChild.textContent=t("Поміняй дві частини місцями.","Tap two pieces to swap them.");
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
    for(const [player,points] of lines)paint(player,points);
    el(root,"div","ob-help",(done?t("Готово","Done"):mine?t("Твоя лінія","Your stroke"):
      t("Черга друга","Friend’s turn"))+" · "+lines.length+"/24");
    if(!mine)return;
    paper.style.touchAction="none";
    let id=null, points=[];
    function add(e){
      const rect=paper.getBoundingClientRect();
      const unit=n=>Math.max(0,Math.min(255,Math.round(255*n)));
      const x=unit((e.clientX-rect.left)/rect.width),y=unit((e.clientY-rect.top)/rect.height);
      if(x===points.at(-2)&&y===points.at(-1))return;
      if(points.length>=128)points=points.filter((_,i)=>i%4<2);
      points.push(x,y);
      ctx.clearRect(0,0,256,256);
      for(const [player,line] of lines)paint(player,line);
      paint(s.me,points);
    }
    paper.onpointerdown=e=>{
      if(id!==null||e.button!==0)return;
      id=e.pointerId; paper.setPointerCapture(id); points=[]; add(e);
    };
    paper.onpointermove=e=>{if(e.pointerId===id)add(e);};
    paper.onpointercancel=paper.onlostpointercapture=e=>{
      if(e.pointerId!==id)return;
      id=null;ctx.clearRect(0,0,256,256);
      for(const [player,line] of lines)paint(player,line);
    };
    paper.onpointerup=e=>{
      if(e.pointerId!==id)return;
      add(e);id=null;send({points});
    };
  };
  games.offer = ({hub,body,view,warning},restart) => {
    function setup(game) {
      const [title, desc] = labels[game];
      view("board",title);
      const options = {};
      el(body,"p","pair-help",desc);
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
          if (submit.isConnected && hub.open) hub.close();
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
        } catch (err) {
          if (submit.isConnected) warning.textContent = err.rejected ? err.message : failed;
        } finally { opening = submit.disabled = false; }
      };
    }
    if(restart&&Object.hasOwn(labels,restart))return setup(restart);
    const shelf=el(body,"div","ob-resume-list");
    body.prepend(shelf);
    let stamp="";
    refreshShelf=()=>{
      if(!shelf.isConnected)return;
      const rounds=[...known.values()].filter(s=>s.status==="active"&&s.board&&s.until>Date.now()&&box.contains(document.getElementById("msg-"+s.id)))
        .sort((a,b)=>Number(myMove(b))-Number(myMove(a))||b.id-a.id);
      const next=rounds.map(s=>s.id+"."+s.revision).join(",");
      if(next===stamp)return;
      stamp=next;shelf.replaceChildren();
      for(const s of rounds){
        const btn=el(shelf,"button","ob-resume-btn");
        btn.dataset.ready=String(myMove(s));
        el(btn,"strong","",labels[s.game][0]);
        el(btn,"small","",summary(s)+" ›");
        btn.onclick=()=>{
          const row=document.getElementById("msg-"+s.id);
          if(blocked||!row||!box.contains(row))return;
          hub.close();
          row.querySelector('.ob-fold[aria-expanded="false"]')?.click();
          requestAnimationFrame(()=>row.scrollIntoView({block:"center"}));
        };
      }
    };
    refreshShelf();
    const quick = el(body,"div","ob-quick");
    const puzzle = el(quick,"button","ob-feature",labels.puzzle[0]);
    puzzle.dataset.activity = "puzzle";
    puzzle.onclick = () => setup("puzzle");
    const more = el(quick,"button","ob-more",t("Ще 6 ігор  ›","6 more games  ›"));
    more.dataset.activity = "boards";
    more.onclick = () => {
      view("boards",t("Ігри в чаті","Chat games"));
      const list = el(body,"div","ob-list");
      for (const [game,[name,desc]] of Object.entries(labels)) {
        if (game === "puzzle") continue;
        const button = el(list,"button","ob-entry");
        button.dataset.activity = game;
        const copy = el(button,"span","");
        el(copy,"strong","",name);
        el(copy,"small","",desc);
        button.onclick = () => setup(game);
      }
    };
  };
  box.addEventListener("chatupdate",({detail}) => (detail.board_cards || []).forEach(s => remember(s)));
  box.addEventListener("messagechange",({detail}) => {
    if (!detail.deleted) return;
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
    known.clear();
    refreshShelf();
    box.querySelectorAll(".ob-panel").forEach(p=>p.remove());
    document.querySelectorAll(".ob-images").forEach(el=>el.remove());
  }
  box.addEventListener("chatdenied",clear);
  document.addEventListener("orysa:chat-locked",clear);
  window.addEventListener("orysa:depart",clear);
  JSON.parse(box.dataset.boardCards || "[]").forEach(s=>remember(s));
  delete box.dataset.boardCards;
})();
